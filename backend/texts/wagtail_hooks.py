"""Admin editor for interface texts (Praxisleitung): search, filter, edit one language at a time."""

import django_filters
from django import forms
from django.conf import settings
from django.db.models import Exists, OuterRef
from django.utils.text import Truncator
from django.utils.translation import gettext_lazy as _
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
