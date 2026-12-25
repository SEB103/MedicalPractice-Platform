from django import template
from django.conf import settings

from config.site import site_url

register = template.Library()


@register.simple_tag
def practice_admin_name() -> str:
    """Admin title, e.g. "Praxis Linden · Verwaltung" (``WAGTAIL_SITE_NAME``)."""
    return settings.WAGTAIL_SITE_NAME


@register.simple_tag
def frontend_url(path: str) -> str:
    """Absolute link into the patient website, e.g. ``{% frontend_url "/impressum" %}``."""
    return site_url(path)
