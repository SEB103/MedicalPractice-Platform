"""Admin editor for interface texts (Praxisleitung): search, filter, edit one language at a time."""

import django_filters
from django import forms
from django.conf import settings
from django.db.models import Exists, OuterRef
from django.utils.text import Truncator
from wagtail import hooks
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.forms import WagtailAdminModelForm
from wagtail.admin.ui.tables import BooleanColumn, Column, TitleColumn
from wagtail.admin.viewsets.model import ModelViewSet

from .catalog import placeholders
from .models import Text


def sections():
    return [(s, s) for s in Text.objects.order_by("section").values_list("section", flat=True).distinct()]


class TextFilterSet(WagtailFilterSet):
    language = django_filters.ChoiceFilter(choices=settings.LANGUAGES, label="Sprache")
    section = django_filters.ChoiceFilter(choices=sections, label="Bereich")
    untranslated = django_filters.BooleanFilter(
        label="Nur Texte ohne deutsche Übersetzung", method="filter_untranslated", widget=forms.CheckboxInput
    )
    edited_by_practice = django_filters.BooleanFilter(label="Von der Praxis geändert")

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
            expected = ", ".join(f"{{{p}}}" for p in sorted(placeholders(source))) or "keine"
            raise forms.ValidationError(
                f"Platzhalter müssen erhalten bleiben: {expected}. Sie werden beim Anzeigen ersetzt."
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
    menu_label = "Texte der Website"
    add_to_settings_menu = True
    form_fields = ["value"]
    copy_view_enabled = False
    inspect_view_enabled = False
    filterset_class = TextFilterSet
    search_fields = ["key", "value"]
    list_per_page = 50
    list_display = [
        TitleColumn("key", label="Schlüssel"),
        Column("language", label="Sprache"),
        Column("value", label="Text", accessor=short_value),
        BooleanColumn("edited_by_practice", label="Geändert"),
    ]

    def get_form_class(self, for_update=False):
        return TextForm


@hooks.register("register_admin_viewset")
def register_text_viewset():
    return TextViewSet("texts")
