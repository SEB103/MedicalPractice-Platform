from django.conf import settings
from django.templatetags.static import static
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin import messages
from wagtail.admin.ui.tables import Column
from wagtail.admin.views import generic
from wagtail.admin.viewsets.model import ModelViewSet, ModelViewSetGroup

from appointments.conflicts import booked_in_block, booked_on_holidays
from cms.checks import go_live_problems

from .admin_setup import GoLiveWarning, SetupPanel, is_practice_lead, setup_checklist
from .models import Closure, RecurringBlock, ScheduleSettings, Service, SpecialHours, WeeklyWindow

SHOWN_CONFLICTS = 5


def warn_about_booked(request, appointments) -> None:
    """Name the start times (never the patients) of appointments a saved rule does not change."""
    if not appointments:
        return
    starts = [date_format(timezone.localtime(a.start), "d.m.Y H:i") for a in appointments[:SHOWN_CONFLICTS]]
    if len(appointments) > SHOWN_CONFLICTS:
        starts.append("…")
    text = _("Appointments already booked in this time: %(count)s (%(starts)s). They stay; check them in the calendar.")
    messages.warning(request, text % {"count": len(appointments), "starts": ", ".join(starts)})


class ServiceViewSet(ModelViewSet):
    model = Service
    icon = "list-ul"
    menu_label = _("Appointment types")
    list_display = ["title", "duration_minutes", "is_active"]
    copy_view_enabled = False


class WeeklyWindowViewSet(ModelViewSet):
    model = WeeklyWindow
    icon = "time"
    menu_label = _("Consultation times")
    form_fields = ["weekday", "start", "end"]
    list_display = ["__str__"]


class ClosureViewSet(ModelViewSet):
    model = Closure
    icon = "warning"
    menu_label = _("Closures & holidays")
    form_fields = ["start_date", "end_date", "reason", "internal_note"]
    list_display = ["start_date", "end_date", "reason", "internal_note"]


class SpecialHoursViewSet(ModelViewSet):
    model = SpecialHours
    icon = "calendar-alt"
    menu_label = _("Special consultation times")
    form_fields = ["date", "start", "end"]
    list_display = ["date", "start", "end"]


class WarnAboutBookedMixin:
    def form_valid(self, form):
        response = super().form_valid(form)
        warn_about_booked(self.request, booked_in_block(self.object))
        return response


class RecurringBlockCreateView(WarnAboutBookedMixin, generic.CreateView):
    pass


class RecurringBlockEditView(WarnAboutBookedMixin, generic.EditView):
    pass


class RecurringBlockViewSet(ModelViewSet):
    model = RecurringBlock
    icon = "rotate"
    menu_label = _("Recurring blocks")
    form_fields = ["weekday", "start", "end", "every_weeks", "valid_from", "valid_until", "note"]
    list_display = [
        "__str__",
        Column("get_every_weeks_display", label=_("Repeats")),
        "valid_from",
        "valid_until",
    ]
    add_view_class = RecurringBlockCreateView
    edit_view_class = RecurringBlockEditView


class PracticeSettingsGroup(ModelViewSetGroup):
    menu_label = _("Practice settings")
    menu_icon = "cog"
    menu_order = 120
    items = (ServiceViewSet, WeeklyWindowViewSet, ClosureViewSet, SpecialHoursViewSet, RecurringBlockViewSet)


@hooks.register("register_admin_viewset")
def register_practice_settings():
    return PracticeSettingsGroup()


@hooks.register("after_edit_setting")
def warn_about_appointments_on_holidays(request, instance):
    if isinstance(instance, ScheduleSettings):
        warn_about_booked(request, booked_on_holidays())


@hooks.register("insert_global_admin_css")
def status_badge_css():
    return format_html('<link rel="stylesheet" href="{}">', static("practice/admin-status.css"))


@hooks.register("construct_homepage_panels")
def add_setup_panel(request, panels):
    """Open setup steps for the Praxisleitung; nothing once the practice is set up."""
    if not is_practice_lead(request.user):
        return
    items = setup_checklist()
    if not all(item.done for item in items):
        panels.insert(0, SetupPanel(items))
    if settings.SITE_PUBLIC and (problems := go_live_problems()):
        panels.insert(0, GoLiveWarning(problems))
