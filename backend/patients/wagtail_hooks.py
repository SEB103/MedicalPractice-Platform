import json

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from wagtail import hooks
from wagtail.admin.ui.tables import Column, TitleColumn
from wagtail.admin.views.generic import CreateView, EditView, InspectView
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.log_actions import log

from notifications.live import pending_registrations
from notifications.services import warn_if_email_failed
from practice.admin_ui import CountedMenuItem, LocalTimeInspectMixin, StatusBadgeColumn

from . import erasure, invitations, services
from .export import patient_data
from .models import Patient
from .retention import stale_registrations

FORM_FIELDS = [
    "first_name",
    "last_name",
    "birth_date",
    "email",
    "phone",
    "street",
    "postal_code",
    "city",
    "reminders_enabled",
    "phone_reminders_enabled",
]


@hooks.register("register_log_actions")
def register_patient_log_actions(actions):
    actions.register_action("patients.create", _("Patient created"), _("Patient created"))
    actions.register_action("patients.approve", _("Patient approved"), _("Patient approved"))
    actions.register_action("patients.reject", _("Patient rejected"), _("Patient rejected"))
    actions.register_action("patients.block", _("Patient blocked"), _("Patient blocked"))
    actions.register_action("patients.unblock", _("Patient unblocked"), _("Patient unblocked"))
    actions.register_action("patients.reopen", _("Registration reopened"), _("Registration reopened"))
    actions.register_action("patients.register", _("Registration via the website"), _("Registration via the website"))
    for key, label in (
        ("patients.invite", _("Invited to the website")),
        ("patients.invitation_accepted", _("Invitation accepted")),
        ("patients.email_changed", _("E-mail address changed by the patient")),
        ("patients.reminders_consent", _("Consent to reminders given by the patient")),
        ("patients.reminders_consent_staff", _("Consent to reminders recorded by the practice")),
        ("patients.reminders_withdrawn", _("Consent to reminders withdrawn")),
        ("patients.phone_reminders_consent", _("Consent to reminders by phone or SMS given by the patient")),
        ("patients.phone_reminders_consent_staff", _("Consent to reminders by phone or SMS recorded by the practice")),
        ("patients.phone_reminders_withdrawn", _("Consent to reminders by phone or SMS withdrawn")),
        ("patients.called", _("Patient called")),
        ("patients.call_reopened", _("Call marked as open again")),
    ):
        actions.register_action(key, label, label)
    actions.register_action(
        "patients.account_deleted",
        _("Website account deleted by the patient"),
        _("Website account deleted by the patient"),
    )
    actions.register_action("patients.link", _("Account linked to patient"), _("Account linked to patient"))
    actions.register_action("patients.data_export", _("Data export created"), _("Data export created"))
    actions.register_action("patients.erased", _("Patient deleted on request"), _("Patient deleted on request"))


def future_appointments(patient: Patient):
    return patient.appointments.filter(status__in=("requested", "confirmed"), start__gt=timezone.now())


def record_url(patient: Patient) -> str:
    return reverse("patients:inspect", args=[patient.pk])


def match_label(patient: Patient) -> str:
    if patient.source == Patient.Source.WEBSITE and patient.status == Patient.Status.PENDING:
        if services.possible_matches(patient).exists():
            return _("Possible match")
    return ""


class PatientTitleMixin:
    """Show the patient's name in admin headings; ``str()`` stays anonymous for audit logs."""

    def get_page_subtitle(self):
        return f"{self.object.last_name}, {self.object.first_name}"


class PatientEditView(PatientTitleMixin, EditView):
    @transaction.atomic
    def save_instance(self):
        patient = super().save_instance()
        for channel, (field, _consent, _action) in services.REMINDER_CHANNELS.items():
            services.set_reminders(patient, self.form.cleaned_data[field], by=self.request.user, channel=channel)
        return patient


class PatientCreateView(CreateView):
    """Patients entered by the practice are approved immediately and need no website account."""

    def save_instance(self):
        return services.create_by_staff(by=self.request.user, **self.form.cleaned_data)


class PatientRecordView(LocalTimeInspectMixin, PatientTitleMixin, InspectView):
    template_name = "patients/admin/record.html"

    def get_reminders_enabled_display_value(self):
        return _("Yes") if self.object.reminders_enabled else _("No")

    def get_phone_reminders_enabled_display_value(self):
        return _("Yes") if self.object.phone_reminders_enabled else _("No")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        patient = self.object
        pending_registration = patient.source == Patient.Source.WEBSITE and patient.status == Patient.Status.PENDING
        user = self.request.user
        context.update(
            matches=services.possible_matches(patient).filter(user__isnull=True, status="approved")
            if pending_registration
            else [],
            appointments=patient.appointments.select_related("service").order_by("-start"),
            waitlist=patient.waitlist.filter(date_to__gt=timezone.localdate()).select_related("service"),
            can_approve=user.has_perm("patients.approve_patient"),
            can_block=user.has_perm("patients.block_patient"),
            can_invite=user.has_perm("patients.change_patient"),
            can_export=user.has_perm("patients.export_patient"),
            can_erase=user.has_perm("patients.erase_patient"),
            invite_blocked=invitations.can_invite(patient) if not patient.user_id else None,
            pending_registration=pending_registration,
            linkable_fields=[(f, Patient._meta.get_field(f).verbose_name) for f in sorted(services.LINKABLE_FIELDS)],
        )
        return context


class PatientViewSet(ModelViewSet):
    model = Patient
    name = "patients"
    icon = "user"
    menu_label = _("Patients")
    menu_order = 110
    add_to_admin_menu = True
    form_fields = FORM_FIELDS
    add_view_class = PatientCreateView
    edit_view_class = PatientEditView
    inspect_view_enabled = True
    inspect_view_class = PatientRecordView
    inspect_view_fields = FORM_FIELDS + [
        "reminders_consent_at",
        "phone_reminders_consent_at",
        "status",
        "source",
        "created_at",
        "approved_at",
        "account_linked_at",
    ]
    copy_view_enabled = False
    search_fields = ["last_name", "first_name", "email"]
    list_filter = ["status", "source"]
    list_display = [
        TitleColumn("last_name", label=_("Last name"), get_url=record_url),
        "first_name",
        "birth_date",
        StatusBadgeColumn("status", label=_("Status"), accessor="get_status_display"),
        Column("source", label=_("Source"), accessor="get_source_display"),
        Column("match", label=_("Note"), accessor=match_label),
    ]

    @cached_property
    def menu_item_class(self):
        viewset = self

        class PatientMenuItem(CountedMenuItem):
            live_key = "registrations"

            def is_shown(self, request):
                return viewset.permission_policy.user_has_any_permission(
                    request.user, viewset.index_view_class.any_permission_required
                )

            def get_count(self, request) -> int:
                return pending_registrations()

        return PatientMenuItem


patient_viewset = PatientViewSet()


@hooks.register("register_admin_viewset")
def register_patient_viewset():
    return patient_viewset


ACTIONS = {
    "approve": ("patients.approve_patient", services.approve, _("Patient approved.")),
    "reject": ("patients.approve_patient", services.reject, _("Registration rejected.")),
    "reopen": ("patients.approve_patient", services.reopen, _("The registration is open again.")),
    "unblock": ("patients.block_patient", services.unblock, _("Patient unblocked.")),
}


@require_POST
def patient_action(request, pk, action):
    if action not in ACTIONS:
        raise PermissionDenied
    permission, func, message = ACTIONS[action]
    if not request.user.has_perm(permission):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=pk)
    try:
        func(patient, by=request.user)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return redirect(record_url(patient))
    messages.success(request, message)
    warn_if_email_failed(request, patient)
    if action in ("reopen", "unblock") and patient in stale_registrations()[1]:
        messages.warning(
            request,
            _("This registration is older than six months and is deleted tonight unless you approve or link it today."),
        )
    return redirect(record_url(patient))


def patient_block(request, pk):
    """Confirmation page; optionally cancels the future appointments of the patient."""
    if not request.user.has_perm("patients.block_patient"):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=pk)
    if patient.status == Patient.Status.BLOCKED:
        return redirect(record_url(patient))
    if request.method == "POST":
        cancelled = services.block(
            patient, by=request.user, cancel_appointments=bool(request.POST.get("cancel_appointments"))
        )
        text = _("Patient blocked.")
        if cancelled:
            text = f"{text} " + _("%(count)s future appointment(s) were cancelled.") % {"count": len(cancelled)}
        messages.success(request, text)
        for appointment in cancelled:
            if any(getattr(appointment, f"email_{x}", False) for x in ("failed", "switched_off", "unconfirmed")):
                warn_if_email_failed(request, appointment)
                break
        return redirect(record_url(patient))
    context = {"patient": patient, "future_count": future_appointments(patient).count()}
    return render(request, "patients/admin/block_confirm.html", context)


@require_POST
def patient_link(request, pk):
    if not request.user.has_perm("patients.approve_patient"):
        raise PermissionDenied
    registration = get_object_or_404(Patient, pk=pk)
    target = get_object_or_404(Patient, pk=request.POST.get("target"))
    try:
        target = services.link_registration(
            registration, target, by=request.user, copy_fields=request.POST.getlist("copy_fields")
        )
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return redirect(record_url(registration))
    messages.success(request, _("Account linked to the existing patient record."))
    warn_if_email_failed(request, target)
    return redirect(record_url(target))


@require_POST
def patient_invite(request, pk):
    if not request.user.has_perm("patients.change_patient"):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=pk)
    try:
        invitations.send_invitation(patient, by=request.user)
    except invitations.InvitationError as error:
        messages.error(request, str(error))
        return redirect(record_url(patient))
    messages.success(request, _("Invitation sent."))
    warn_if_email_failed(request, patient)
    return redirect(record_url(patient))


def patient_export(request, pk):
    """Datenauskunft: printable page, or ``?format=json`` as a download (Art. 15/20 DSGVO)."""
    if not request.user.has_perm("patients.export_patient"):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=pk)
    data = patient_data(patient)
    as_json = request.GET.get("format") == "json"
    log(
        instance=patient,
        action="patients.data_export",
        user=request.user,
        title=f"Patient #{patient.pk}",
        data={"format": "json" if as_json else "html"},
    )
    if as_json:
        response = HttpResponse(
            json.dumps(data, ensure_ascii=False, indent=2), content_type="application/json; charset=utf-8"
        )
        response["Content-Disposition"] = f'attachment; filename="datenauskunft-{patient.pk}.json"'
        response["Cache-Control"] = "no-store"
        return response
    response = render(request, "patients/admin/data_export.html", {"patient": patient, "data": data})
    response["Cache-Control"] = "no-store"
    return response


def patient_erase(request, pk):
    """Delete a patient with all data after typing the last name as confirmation (Art. 17 DSGVO)."""
    if not request.user.has_perm("patients.erase_patient"):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=pk)
    error = ""
    if request.method == "POST":
        if erasure.confirmation_matches(patient, request.POST.get("last_name", "")):
            result = erasure.erase_patient(patient, by=request.user)
            text = _("Patient #%(patient)s was deleted with %(count)s appointment(s).") % {
                "patient": result.patient_id,
                "count": result.appointments_deleted,
            }
            if result.cancelled:
                text += " " + _("%(count)s future appointment(s) were cancelled first.") % {"count": result.cancelled}
            messages.success(request, text)
            return redirect("patients:index")
        error = _("The last name does not match. Nothing was deleted.")
    context = {
        "patient": patient,
        "error": error,
        "appointment_count": patient.appointments.count(),
        "future_count": future_appointments(patient).count(),
    }
    return render(request, "patients/admin/erase_confirm.html", context)


@hooks.register("register_admin_urls")
def register_patient_action_urls():
    return [
        path("patients/<int:pk>/export/", patient_export, name="patients_export"),
        path("patients/<int:pk>/block/", patient_block, name="patients_block"),
        path("patients/<int:pk>/erase/", patient_erase, name="patients_erase"),
        path("patients/<int:pk>/invite/", patient_invite, name="patients_invite"),
        path("patients/<int:pk>/link/", patient_link, name="patients_link"),
        path("patients/<int:pk>/<str:action>/", patient_action, name="patients_action"),
    ]
