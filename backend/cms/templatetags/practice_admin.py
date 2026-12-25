from django import template
from django.conf import settings
from django.utils.translation import gettext as _

from config.site import site_url

register = template.Library()


@register.simple_tag
def practice_admin_name() -> str:
    """Admin title in the language of the staff member, e.g. "Praxis Linden · Verwaltung"."""
    return f"{settings.PRACTICE_NAME} · {_('Administration')}"


@register.simple_tag
def frontend_url(path: str) -> str:
    """Absolute link into the patient website, e.g. ``{% frontend_url "/impressum" %}``."""
    return site_url(path)
