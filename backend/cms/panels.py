"""Admin panels for practice content in German and English (ADR 0006)."""

from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import HelpPanel, ObjectList, TabbedInterface


def language_tabs(german: list, english: list, shared: list | None = None) -> TabbedInterface:
    """Admin tabs "German | English"; the English tab says that empty fields show the German text."""
    english_help = HelpPanel(
        content=_("Optional. Where an English field is empty, English visitors see the German text.")
    )
    tabs = [ObjectList(german, heading=_("German")), ObjectList([english_help, *english], heading=_("English"))]
    if shared:
        tabs.append(ObjectList(shared, heading=_("Settings")))
    return TabbedInterface(tabs)
