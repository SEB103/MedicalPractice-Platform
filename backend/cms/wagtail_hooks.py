from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from config.site import site_url

from .admin_branding import accent_css, admin_accent, admin_accent_dark
from .models import Appearance, FaqItem, LegalPage


class FaqViewSet(SnippetViewSet):
    model = FaqItem
    icon = "help"
    menu_label = _("FAQ")
    list_display = ["question", "sort_order"]


class LegalPageViewSet(SnippetViewSet):
    model = LegalPage
    icon = "doc-full"
    menu_label = _("Legal pages")
    list_display = ["__str__", "title", "reviewed_at"]


class WebsiteGroup(SnippetViewSetGroup):
    menu_label = _("Website")
    menu_icon = "globe"
    menu_order = 130
    items = (FaqViewSet, LegalPageViewSet)


register_snippet(WebsiteGroup)


@hooks.register("insert_global_admin_css")
def practice_branding_css():
    """Admin accent colour follows the website palette; the favicon is the practice logo."""
    appearance = Appearance.load()
    return format_html(
        '<style>{}</style><link rel="icon" href="{}">',
        accent_css(admin_accent(appearance), admin_accent_dark(appearance)),
        static("cms/practice-logo.svg"),
    )


@hooks.register("register_admin_menu_item")
def legal_menu_item():
    """Impressum, Datenschutz and licences of the website stay one click away for the team, too."""
    return MenuItem(
        _("Legal (website)"),
        site_url("/rechtliches"),
        icon_name="doc-full",
        order=10000,
        attrs={"target": "_blank", "rel": "noopener"},
    )
