import json

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.functional import cached_property
from django.views.decorators.http import require_POST
from wagtail import hooks
from wagtail.log_actions import log
from wagtail.admin.ui.tables import Column, TitleColumn
from wagtail.admin.views.generic import CreateView, EditView, InspectView
from wagtail.admin.viewsets.model import ModelViewSet

from notifications.services import warn_if_email_failed
from notifications.live import pending_registrations
from practice.admin_ui import CountedMenuItem, LocalTimeInspectMixin, StatusBadgeColumn

from . import erasure, invitations, services
from .export import patient_data
from .models import Patient

FORM_FIELDS = [
    "first_name", "last_name", "birth_date", "email", "phone", "street", "postal_code", "city",
    "reminders_enabled",
]


@hooks.register("register_log_actions")
def register_patient_log_actions(actions):
    actions.register_action("patients.create", "Patient angelegt", "Patient angelegt")
    actions.register_action("patients.approve", "Patient freigegeben", "Patient freigegeben")
    actions.register_action("patients.reject", "Patient abgelehnt", "Patient abgelehnt")
    actions.register_action("patients.block", "Patient gesperrt", "Patient gesperrt")
    actions.register_action(
        "patients.register", "Registrierung über die Website", "Registrierung über die Website"
    )
    for key, label in (
        ("patients.invite", "Zur Website eingeladen"),
        ("patients.invitation_accepted", "Einladung angenommen"),
    ):
        actions.register_action(key, label, label)
    actions.register_action(
        "patients.account_deleted", "Website-Konto vom Patienten gelöscht", "Website-Konto vom Patienten gelöscht"
    )
    actions.register_action(
        "patients.link", "Konto mit Patient verbunden", "Konto mit Patient verbunden"
    )
    actions.register_action("patients.data_export", "Datenauskunft erstellt", "Datenauskunft erstellt")
    actions.register_action("patients.erased", "Patient auf Wunsch gelöscht", "Patient auf Wunsch gelöscht")


def record_url(patient: Patient) -> str:
    return reverse("patients:inspect", args=[patient.pk])


def match_label(patient: Patient) -> str:
    if patient.source == Patient.Source.WEBSITE and patient.status == Patient.Status.PENDING:
        if services.possible_matches(patient).exists():
            return "Mögliche Übereinstimmung"
    return ""


class PatientTitleMixin:
    """Show the patient's name in admin headings; ``str()`` stays anonymous for audit logs."""

    def get_page_subtitle(self):
        return f"{self.object.last_name}, {self.object.first_name}"


class PatientEditView(PatientTitleMixin, EditView):
    pass


class PatientCreateView(CreateView):
    """Patients entered by the practice are approved immediately and need no website account."""

    def save_instance(self):
        return services.create_by_staff(by=self.request.user, **self.form.cleaned_data)


class PatientRecordView(LocalTimeInspectMixin, PatientTitleMixin, InspectView):
    template_name = "patients/admin/record.html"

    def get_reminders_enabled_display_value(self):
        return "Ja" if self.object.reminders_enabled else "Nein"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        patient = self.object
        pending_registration = (
            patient.source == Patient.Source.WEBSITE and patient.status == Patient.Status.PENDING
        )
        user = self.request.user
        context.update(
            matches=services.possible_matches(patient).filter(user__isnull=True, status="approved")
            if pending_registration
            else [],
            appointments=patient.appointments.select_related("service").order_by("-start"),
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
    menu_label = "Patienten"
    menu_order = 110
    add_to_admin_menu = True
    form_fields = FORM_FIELDS
    add_view_class = PatientCreateView
    edit_view_class = PatientEditView
    inspect_view_enabled = True
    inspect_view_class = PatientRecordView
    inspect_view_fields = FORM_FIELDS + ["status", "source", "created_at", "approved_at", "account_linked_at"]
    copy_view_enabled = False
    search_fields = ["last_name", "first_name", "email"]
    list_filter = ["status", "source"]
    list_display = [
        TitleColumn("last_name", label="Nachname", get_url=record_url),
        "first_name",
        "birth_date",
        StatusBadgeColumn("status", label="Status", accessor="get_status_display"),
        Column("source", label="Herkunft", accessor="get_source_display"),
        Column("match", label="Hinweis", accessor=match_label),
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
    "approve": ("patients.approve_patient", services.approve, "Patient freigegeben."),
    "reject": ("patients.approve_patient", services.reject, "Registrierung abgelehnt."),
    "block": ("patients.block_patient", services.block, "Patient gesperrt."),
}


@require_POST
def patient_action(request, pk, action):
    if action not in ACTIONS:
        raise PermissionDenied
    permission, func, message = ACTIONS[action]
    if not request.user.has_perm(permission):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=pk)
    func(patient, by=request.user)
    messages.success(request, message)
    warn_if_email_failed(request, patient)
    return redirect(record_url(patient))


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
    messages.success(request, "Konto mit der bestehenden Patientenakte verbunden.")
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
    messages.success(request, "Einladung gesendet.")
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
            text = f"Patient #{result.patient_id} wurde mit {result.appointments_deleted} Termin(en) gelöscht."
            if result.cancelled:
                text += f" {result.cancelled} künftige(r) Termin(e) wurden vorher abgesagt."
            messages.success(request, text)
            return redirect("patients:index")
        error = "Der Nachname stimmt nicht überein. Es wurde nichts gelöscht."
    context = {
        "patient": patient,
        "error": error,
        "appointment_count": patient.appointments.count(),
        "future_count": patient.appointments.filter(
            status__in=("requested", "confirmed"), start__gt=timezone.now()
        ).count(),
    }
    return render(request, "patients/admin/erase_confirm.html", context)


@hooks.register("register_admin_urls")
def register_patient_action_urls():
    return [
        path("patients/<int:pk>/export/", patient_export, name="patients_export"),
        path("patients/<int:pk>/erase/", patient_erase, name="patients_erase"),
        path("patients/<int:pk>/invite/", patient_invite, name="patients_invite"),
        path("patients/<int:pk>/link/", patient_link, name="patients_link"),
        path("patients/<int:pk>/<str:action>/", patient_action, name="patients_action"),
    ]
