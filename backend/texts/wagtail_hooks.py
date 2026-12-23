"""Admin editor for interface texts (Praxisleitung): search, filter, edit one language at a time.

Also the admin help (all staff): the F1 / "?" help panel per screen and the practice handbook.
"""

import django_filters
from django import forms
from django.conf import settings
from django.db.models import Exists, OuterRef
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.text import Truncator
from django.utils.translation import gettext_lazy as _
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.tables import BooleanColumn, Column, TitleColumn
from wagtail.admin.viewsets.model import ModelViewSet

from . import admin_help
from .catalog import placeholders, t
from .models import Text


def sections():
    return [(s, s) for s in Text.objects.order_by("section").values_list("section", flat=True).distinct()]


class TextFilterSet(WagtailFilterSet):
    language = django_filters.ChoiceFilter(choices=settings.LANGUAGES, label=_("Language"))
    section = django_filters.ChoiceFilter(choices=sections, label=_("Area"))
    untranslated = django_filters.BooleanFilter(
        label=_("Only texts without a German translation"), method="filter_untranslated", widget=forms.CheckboxInput
    )
    edited_by_practice = django_filters.BooleanFilter(label=_("Changed by the practice"))

    class Meta:
        model = Text
        fields = ["language", "section", "edited_by_practice"]

    def filter_untranslated(self, queryset, name, value):
        if not value:
            return queryset
        german = Text.objects.filter(key=OuterRef("key"), language="de").exclude(value="")
        return queryset.filter(language=settings.SOURCE_LANGUAGE).exclude(Exists(german))


class TextForm(WagtailAdminModelForm):
    class Meta:
        model = Text
        fields = ["value"]
        widgets = {"value": forms.Textarea(attrs={"rows": 4})}

    def clean_value(self):
        value = self.cleaned_data["value"]
        source = (
            Text.objects.filter(key=self.instance.key, language=settings.SOURCE_LANGUAGE)
            .values_list("value", flat=True)
            .first()
        )
        if source is not None and placeholders(value) != placeholders(source):
            expected = ", ".join(f"{{{p}}}" for p in sorted(placeholders(source))) or _("none")
            raise forms.ValidationError(
                _("Placeholders must be kept: %(expected)s. They are replaced when the text is shown.")
                % {"expected": expected}
            )
        return value

    def save(self, commit=True):
        self.instance.edited_by_practice = True
        return super().save(commit)


def short_value(text: Text) -> str:
    return Truncator(text.value).chars(90)


class TextViewSet(ModelViewSet):
    model = Text
    icon = "doc-full"
    menu_label = _("Website texts")
    add_to_settings_menu = True
    form_fields = ["value"]
    copy_view_enabled = False
    inspect_view_enabled = False
    filterset_class = TextFilterSet
    search_fields = ["key", "value"]
    list_per_page = 50
    list_display = [
        TitleColumn("key", label=_("Key")),
        Column("language", label=_("Language")),
        Column("value", label=_("Text"), accessor=short_value),
        BooleanColumn("edited_by_practice", label=_("Changed")),
    ]

    def get_form_class(self, for_update=False):
        return TextForm


@hooks.register("register_admin_viewset")
def register_text_viewset():
    return TextViewSet("texts")


def help_topic_view(request):
    """The help panel's content for the admin screen at ``?path=`` (an HTML fragment)."""
    topic = admin_help.topic_for(request.GET.get("path", ""))
    context = {"topic": topic, "title_key": admin_help.title_key(topic), "body_key": admin_help.body_key(topic)}
    return render(request, "texts/admin/help_panel.html", context)


def handbook_view(request):
    chapters = [
        {"topic": topic, "title": t(admin_help.title_key(topic)), "body": t(admin_help.body_key(topic))}
        for topic in admin_help.HANDBOOK
    ]
    return render(request, "texts/admin/handbook.html", {"chapters": chapters})


@hooks.register("register_admin_urls")
def register_help_urls():
    # Wagtail wraps these in its admin login and "access admin" permission check.
    return [
        path("help/", handbook_view, name="admin_handbook"),
        path("help/topic/", help_topic_view, name="admin_help_topic"),
    ]


@hooks.register("register_help_menu_item")
def register_handbook_menu_item():
    return MenuItem(
        _("Practice handbook"), reverse("admin_handbook"), name="practice-handbook", icon_name="help", order=100
    )


@hooks.register("construct_help_menu")
def hide_wagtail_release_links(request, menu_items):
    """Wagtail's own release notes and editor guide (English, external) do not help the practice."""
    menu_items[:] = [
        item for item in menu_items if item.name != "editor-guide" and not item.name.startswith("whats-new-in-wagtail")
    ]


@hooks.register("insert_global_admin_css")
def help_styles():
    return format_html('<link rel="stylesheet" href="{}">', static("texts/admin-help.css"))


@hooks.register("insert_global_admin_js")
def help_script():
    return format_html(
        '<script src="{}" data-topic-url="{}" data-label="{}" defer></script>',
        static("texts/admin-help.js"),
        reverse("admin_help_topic"),
        _("Help for this page (F1)"),
    )
