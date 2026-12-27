from datetime import date, datetime, time, timedelta

import django_filters
from django import forms
from django.conf import settings as django_settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from wagtail import hooks
from wagtail.admin.filters import DateRangePickerWidget, WagtailFilterSet
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.components import Component
from wagtail.admin.ui.tables import Column, TitleColumn
from wagtail.admin.views.generic import CreateView, EditView, InspectView
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.admin.widgets import AdminDateTimeInput

from notifications.live import open_requests, pending_registrations
from notifications.services import warn_if_email_failed
from patients.models import Patient
from practice.admin_ui import CountedMenuItem, LocalTimeInspectMixin, StatusBadgeColumn
from practice.models import ScheduleSettings, Service

from . import services
from .availability import local_dt, staff_slots
from .calendar import build_week, week_start
from .models import ACTIVE_STATUSES, Appointment
from .statistics import COLUMNS, csv_text, first_month, months_between, read_period, statistics
from .widgets import AdminSlotPickerInput, SlotPickerInput

ACTIONS_LOG = {
    "request": _("Appointment requested"),
    "cancel": _("Appointment cancelled"),
    "confirm": _("Appointment confirmed"),
    "decline": _("Appointment declined"),
    "no_show": _("No-show"),
    "no_show_undone": _("No-show undone"),
    "book": _("Appointment entered by the practice"),
    "block": _("Time blocked"),
    "reschedule": _("Appointment moved"),
    "patient_cancel": _("Appointment cancelled by the patient"),
    "purged": _("Old appointments deleted automatically"),
}


@hooks.register("register_log_actions")
def register_appointment_log_actions(actions):
    for key, label in ACTIONS_LOG.items():
        actions.register_action(f"appointments.{key}", label, label)


def detail_url(appointment: Appointment) -> str:
    return reverse("appointments:inspect", args=[appointment.pk])


def patient_name(appointment: Appointment) -> str:
    patient = appointment.patient
    return f"{patient.last_name}, {patient.first_name}" if patient else f"— ({_('Time blocked')})"


class AppointmentFilterSet(WagtailFilterSet):
    status = django_filters.ChoiceFilter(choices=Appointment.Status.choices, label=_("Status"))
    start = django_filters.DateFromToRangeFilter(
        field_name="start__date", label=_("Date"), widget=DateRangePickerWidget
    )

    class Meta:
        model = Appointment
        fields = ["status"]


class StaffBookingForm(WagtailAdminModelForm):
    """Booking by the practice (e.g. by phone) or, without patient, blocking a time span."""

    class Meta:
        model = Appointment
        fields = ["patient", "service", "start", "end"]
        widgets = {
            "start": AdminSlotPickerInput(attrs={"data-slot-service-input": "id_service"}),
            "end": AdminDateTimeInput,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["patient"].queryset = Patient.objects.filter(status=Patient.Status.APPROVED)
        self.fields["patient"].required = False
        self.fields["patient"].help_text = _("Leave empty to only block time.")
        self.fields["service"].required = False
        self.fields["end"].required = False
        self.fields["end"].help_text = _(
            "Only for blocked time; appointments end automatically after the duration of the appointment type."
        )

    def clean(self):
        data = super().clean()
        if data.get("patient") and not data.get("service"):
            self.add_error("service", _("Please choose an appointment type."))
        if not data.get("patient") and not data.get("end"):
            self.add_error("end", _("Please enter the end for blocked time."))
        return data


class MoveForm(forms.Form):
    """New start of an appointment; also reads the value the browser's date and time chooser sends."""

    start = forms.DateTimeField(label=_("New start"))

    def __init__(self, *args, appointment: Appointment, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["start"].widget = SlotPickerInput(
            attrs={
                "data-slot-service": appointment.service_id or "",
                "data-slot-exclude": appointment.pk,
                "data-slot-day": timezone.localdate(appointment.start).isoformat(),
            }
        )


class SlotQueryForm(forms.Form):
    service = forms.ModelChoiceField(Service.objects.all())  # an appointment may have a retired type
    day = forms.DateField(input_formats=["%Y-%m-%d"])
    exclude = forms.ModelChoiceField(Appointment.objects.all(), required=False)


class DeclineReasonForm(WagtailAdminModelForm):
    class Meta:
        model = Appointment
        fields = ["decline_reason"]


class AppointmentTitleMixin:
    def get_page_subtitle(self):
        start = timezone.localtime(self.object.start)
        return f"{start:%d.%m.%Y %H:%M} · {patient_name(self.object)}"


class AppointmentEditView(AppointmentTitleMixin, EditView):
    pass


class AppointmentCreateView(CreateView):
    def get_initial(self):
        """``?start=YYYY-MM-DDTHH:MM`` (local time) from a free slot in the calendar."""
        initial = super().get_initial()
        try:
            start = datetime.strptime(self.request.GET.get("start", ""), "%Y-%m-%dT%H:%M")
        except ValueError:
            return initial
        return {**initial, "start": timezone.make_aware(start)}

    def save_instance(self):
        data = self.form.cleaned_data
        if data.get("patient"):
            return services.book_by_staff(data["patient"], data["service"], data["start"], by=self.request.user)
        return services.block_time(data["start"], data["end"], by=self.request.user)

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except services.BookingError as error:
            form.add_error(None, str(error))
            self.produced_error_message = str(error)
            return self.form_invalid(form)
        warn_if_email_failed(self.request, self.object)
        return response


class AppointmentDetailView(LocalTimeInspectMixin, AppointmentTitleMixin, InspectView):
    template_name = "appointments/admin/detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_change"] = self.request.user.has_perm("appointments.change_appointment")
        context["patient_label"] = patient_name(self.object)
        if self.object.display_status == "requested":
            context["move_from"] = self.object.kept_original
        context["move_to"] = self.object.pending_move
        if self.object.status in ("requested", "confirmed") and self.object.service_id:
            context["move_form"] = MoveForm(appointment=self.object)
        return context


class AppointmentViewSet(ModelViewSet):
    model = Appointment
    name = "appointments"
    icon = "date"
    menu_label = _("Appointments")
    menu_order = 101
    add_to_admin_menu = True
    add_view_class = AppointmentCreateView
    edit_view_class = AppointmentEditView
    inspect_view_enabled = True
    inspect_view_class = AppointmentDetailView
    inspect_view_fields = ["start", "end", "service", "status", "decline_reason", "created_at"]
    copy_view_enabled = False
    filterset_class = AppointmentFilterSet
    list_display = [
        TitleColumn("start", label=_("Start"), get_url=detail_url),
        Column("patient", label=_("Patient"), accessor=patient_name),
        Column("service", label=_("Appointment type")),
        StatusBadgeColumn("status", label=_("Status"), accessor="display_label"),
    ]

    def get_form_class(self, for_update=False):
        return DeclineReasonForm if for_update else StaffBookingForm


appointment_viewset = AppointmentViewSet()


@hooks.register("register_admin_viewset")
def register_appointment_viewset():
    return appointment_viewset


class RequestsMenuItem(CountedMenuItem):
    live_key = "requests"

    def is_shown(self, request):
        return request.user.has_perm("appointments.change_appointment")

    def get_count(self, request) -> int:
        return open_requests()


@hooks.register("register_admin_menu_item")
def register_requests_menu_item():
    return RequestsMenuItem(
        _("Appointment requests"),
        reverse("appointments:index") + "?status=requested",
        icon_name="mail",
        order=99,
    )


@require_POST
def appointment_action(request, pk, action):
    if not request.user.has_perm("appointments.change_appointment"):
        raise PermissionDenied
    appointment = get_object_or_404(Appointment, pk=pk)
    by = request.user
    try:
        if action == "confirm":
            services.confirm(appointment, by=by)
        elif action == "decline":
            services.decline(appointment, by=by, reason=request.POST.get("reason", ""))
        elif action == "cancel":
            services.cancel_by_practice(appointment, by=by)
        elif action == "no_show":
            services.mark_no_show(appointment, by=by)
        elif action == "undo_no_show":
            services.undo_no_show(appointment, by=by)
        elif action == "reschedule":
            start = forms.DateTimeField().clean(request.POST.get("start"))
            appointment = services.reschedule_by_staff(appointment, start, by=by)
        else:
            raise PermissionDenied
    except (services.BookingError, forms.ValidationError) as error:
        messages.error(request, " ".join(getattr(error, "messages", [str(error)])))
        return redirect(detail_url(appointment))
    messages.success(request, _("Appointment updated."))
    warn_if_email_failed(request, appointment)
    return redirect(detail_url(appointment))


@require_GET
@never_cache
def slots_view(request):
    """Free times of one day for the start fields of the practice team."""
    if not request.user.has_perm("appointments.change_appointment"):
        raise PermissionDenied
    query = SlotQueryForm(request.GET)
    if not query.is_valid():
        return JsonResponse({"slots": []}, status=400)
    data = query.cleaned_data
    slots = staff_slots(data["service"], data["day"], exclude=data["exclude"])
    return JsonResponse({"slots": [f"{timezone.localtime(slot):%H:%M}" for slot in slots]})


def calendar_view(request):
    if not request.user.has_perm("appointments.view_appointment"):
        raise PermissionDenied
    today = timezone.localdate()
    monday = week_start(request.GET.get("week"), today)
    week = build_week(
        monday,
        can_add=request.user.has_perm("appointments.add_appointment"),
        can_edit_blocks=request.user.has_perm("practice.change_recurringblock"),
    )
    return render(
        request,
        "appointments/admin/calendar.html",
        {
            "week": week,
            "today": today,
            "previous": (monday - timedelta(days=7)).isoformat(),
            "next": (monday + timedelta(days=7)).isoformat(),
            "this_week": week_start(None, today) == monday,
        },
    )


def day_list_view(request, day: str):
    """Printable list of one day's appointments for the reception desk."""
    if not request.user.has_perm("appointments.view_appointment"):
        raise PermissionDenied
    try:
        selected = date.fromisoformat(day)
    except ValueError:
        raise Http404 from None
    start = local_dt(selected, time(0))
    appointments = (
        Appointment.objects.filter(
            status__in=ACTIVE_STATUSES, start__gte=start, start__lt=local_dt(selected + timedelta(days=1), time(0))
        )
        .select_related("patient", "service")
        .order_by("start")
    )
    response = render(
        request,
        "appointments/admin/day_list.html",
        {"day": selected, "appointments": appointments, "practice_name": django_settings.PRACTICE_NAME},
    )
    response["Cache-Control"] = "no-store"
    return response


@require_GET
def statistics_view(request):
    """Totals per month and appointment type, without names; also as a CSV file for Excel."""
    if not request.user.has_perm("appointments.view_statistics"):
        raise PermissionDenied
    today = timezone.localdate(timezone=timezone.get_default_timezone())
    choices = months_between(first_month(today), today.replace(day=1))
    start, end = read_period(request.GET.get("from"), request.GET.get("to"), choices)
    report = statistics(start, end)
    if request.GET.get("export") == "csv":
        response = HttpResponse(csv_text(report), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="statistik-{start:%Y-%m}-{end:%Y-%m}.csv"'
        return response
    return render(
        request,
        "appointments/admin/statistics.html",
        {
            "report": report,
            "columns": COLUMNS,
            "months": choices[::-1],
            "start": start,
            "end": end,
            "retention_months": ScheduleSettings.load().appointment_retention_months,
        },
    )


class StatisticsMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.has_perm("appointments.view_statistics")


@hooks.register("register_reports_menu_item")
def register_statistics_menu_item():
    return StatisticsMenuItem(_("Statistics"), reverse("appointments_statistics"), icon_name="table", order=890)


@hooks.register("register_admin_urls")
def register_appointment_action_urls():
    return [
        path("reports/statistics/", statistics_view, name="appointments_statistics"),
        path("calendar/day/<str:day>/print/", day_list_view, name="appointments_day_list"),
        path("appointments/slots/", slots_view, name="appointments_slots"),
        path("appointments/<int:pk>/action/<str:action>/", appointment_action, name="appointments_action"),
        path("calendar/", calendar_view, name="appointments_calendar"),
    ]


class CalendarMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.has_perm("appointments.view_appointment")


@hooks.register("register_admin_menu_item")
def register_calendar_menu_item():
    return CalendarMenuItem(_("Calendar"), reverse("appointments_calendar"), icon_name="calendar", order=100)


class TodayPanel(Component):
    """Dashboard: today's and the next days' appointments plus open work."""

    name = "practice_today"
    order = 10
    template_name = "appointments/admin/today_panel.html"

    def get_context_data(self, parent_context):
        today = timezone.localdate()
        index = reverse("appointments:index")
        upcoming = (
            Appointment.objects.filter(
                status__in=ACTIVE_STATUSES,
                start__date__gte=today,
                start__date__lte=today + timedelta(days=7),
            )
            .select_related("patient", "service")
            .order_by("start")
        )
        return {
            "today": today,
            "upcoming": upcoming,
            "open_requests": open_requests(),
            "pending_patients": pending_registrations(),
            "requests_url": index + "?status=requested",
            "patients_url": reverse("patients:index") + "?status=pending",
        }


@hooks.register("construct_homepage_panels")
def add_today_panel(request, panels):
    if request.user.has_perm("appointments.view_appointment"):
        panels.insert(0, TodayPanel())
