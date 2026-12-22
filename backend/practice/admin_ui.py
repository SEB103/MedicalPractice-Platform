from datetime import datetime

from django.utils import timezone
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.sidebar import LinkMenuItem as LinkMenuItemComponent
from wagtail.admin.ui.tables import Column


class StatusBadgeColumn(Column):
    """Listing column rendering ``status_tone`` of the row object as a coloured badge."""

    cell_template_name = "practice/admin/status_cell.html"


class LocalTimeInspectMixin:
    """Wagtail's inspect template formats datetimes without converting them from UTC."""

    def get_field_display_value(self, field_name, field):
        value = super().get_field_display_value(field_name, field)
        if value is None or value == "":
            return "—"  # instead of "None" or an empty line
        return timezone.localtime(value) if isinstance(value, datetime) else value


class CountedMenuItem(MenuItem):
    """Menu item whose label shows a count, e.g. "Terminanfragen (3)".

    ``live_key`` names the value of the counts endpoint that ``admin-live.js`` uses to keep it current.
    """

    live_key = ""

    def get_count(self, request) -> int:
        raise NotImplementedError

    def render_component(self, request):
        count = self.get_count(request)
        label = f"{self.label} ({count})" if count else str(self.label)
        attrs = {**self.attrs, "data-live-count": self.live_key, "data-live-label": str(self.label)}
        return LinkMenuItemComponent(
            self.name, label, self.url, icon_name=self.icon_name, classname=self.classname, attrs=attrs
        )
