from django.conf import settings
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.viewsets.model import ModelViewSet, ModelViewSetGroup

from cms.checks import go_live_problems

from .admin_setup import GoLiveWarning, SetupPanel, is_practice_lead, setup_checklist
from .models import Closure, Service, SpecialHours, WeeklyWindow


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


class PracticeSettingsGroup(ModelViewSetGroup):
    menu_label = _("Practice settings")
    menu_icon = "cog"
    menu_order = 120
    items = (ServiceViewSet, WeeklyWindowViewSet, ClosureViewSet, SpecialHoursViewSet)


@hooks.register("register_admin_viewset")
def register_practice_settings():
    return PracticeSettingsGroup()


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
