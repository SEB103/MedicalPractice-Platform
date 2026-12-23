"""Template access to interface texts (ADR 0006): templates keep structure, texts live in the catalog.

``{% text "email.common.greeting" %}``, with placeholders ``{% text "key" date=start|textdate:"email.format.date" %}``.
Both use the active language: e-mails render under ``translation.override(patient language)``.
"""

from django import template
from django.utils import dateformat, timezone
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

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


@register.filter
def helptext(value):
    """Plain help text as HTML: blank lines separate paragraphs, lines starting with "- " form lists.

    The text is escaped first; it never carries markup of its own (texts are editable in the admin).
    """
    html = []
    for block in str(value or "").replace("\r\n", "\n").split("\n\n"):
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        group: list[str] = []
        for index, line in enumerate(lines):
            group.append(line)
            is_item = line.startswith("- ")
            if index + 1 == len(lines) or lines[index + 1].startswith("- ") != is_item:
                if is_item:
                    html.append("<ul>" + "".join(f"<li>{conditional_escape(i[2:])}</li>" for i in group) + "</ul>")
                else:
                    html.append("<p>" + "<br>".join(conditional_escape(i) for i in group) + "</p>")
                group = []
    return mark_safe("".join(html))
