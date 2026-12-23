"""Template access to interface texts (ADR 0006): templates keep structure, texts live in the catalog.

``{% text "email.common.greeting" %}``, with placeholders ``{% text "key" date=start|textdate:"email.format.date" %}``.
Both use the active language: e-mails render under ``translation.override(patient language)``.
"""

from django import template
from django.utils import dateformat, timezone

from texts.catalog import t

register = template.Library()


@register.simple_tag
def text(key, **params):
    return t(key, **params)


@register.filter
def textdate(value, format_key):
    """Format a date or datetime with the format stored as text ``format_key`` (local time)."""
    if value is None:
        return ""
    if hasattr(value, "tzinfo") and timezone.is_aware(value):
        value = timezone.localtime(value)
    return dateformat.format(value, t(format_key))
