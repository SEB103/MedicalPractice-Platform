from datetime import datetime

from django.utils import timezone
from wagtail.admin.ui.tables import Column


class StatusBadgeColumn(Column):
    """Listing column rendering ``status_tone`` of the row object as a coloured badge."""

    cell_template_name = "practice/admin/status_cell.html"


class LocalTimeInspectMixin:
    """Wagtail's inspect template formats datetimes without converting them from UTC."""

    def get_field_display_value(self, field_name, field):
        value = super().get_field_display_value(field_name, field)
        return timezone.localtime(value) if isinstance(value, datetime) else value
