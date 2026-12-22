from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag
def practice_admin_name() -> str:
    """Admin title, e.g. "Praxis Linden · Verwaltung" (``WAGTAIL_SITE_NAME``)."""
    return settings.WAGTAIL_SITE_NAME
