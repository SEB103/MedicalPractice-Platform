"""Editable public website content. Empty fields fall back to the prototype texts in the frontend.

Translatable fields have an English twin ``<field>_en`` (see ``cms.localization``)."""

import re

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel, HelpPanel, MultiFieldPanel, ObjectList, TabbedInterface
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting
from wagtail.fields import StreamField

from .blocks import GalleryImageBlock, LegalSectionBlock, SectionBlock, ValueBlock
from .panels import language_tabs

PLACEHOLDER = re.compile(r"\[[^\]]*(ergänzen|eintragen|prüfen)[^\]]*\]", re.IGNORECASE)
IMAGE_FK = dict(null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


@register_setting(icon="home")
class SiteContent(BaseGenericSetting):
    specialty = models.CharField(_("Specialty"), max_length=120, blank=True)
    headline = models.CharField(_("Motto"), max_length=160, blank=True)
    intro = models.TextField(_("Introduction (home page)"), blank=True)
    hero_eyebrow = models.CharField(_("Home page: header line"), max_length=120, blank=True)
    hero_lead = models.CharField(_("Home page: title"), max_length=120, blank=True)
    hero_emphasis = models.CharField(_("Home page: highlight"), max_length=120, blank=True)
    hero_note = models.CharField(_("Home page: note below the image"), max_length=160, blank=True)
    hero_image = models.ForeignKey("wagtailimages.Image", verbose_name=_("Home page: image"), **IMAGE_FK)
    portrait = models.ForeignKey("wagtailimages.Image", verbose_name=_("Portrait (about me)"), **IMAGE_FK)
    values = StreamField([("value", ValueBlock())], blank=True, verbose_name=_("Values (home page)"))
    about = StreamField([("section", SectionBlock())], blank=True, verbose_name=_("About me"))
    gallery = StreamField([("image", GalleryImageBlock())], blank=True, verbose_name=_("Practice pictures"))
    specialty_en = models.CharField(_("Specialty"), max_length=120, blank=True)
    headline_en = models.CharField(_("Motto"), max_length=160, blank=True)
    intro_en = models.TextField(_("Introduction (home page)"), blank=True)
    hero_eyebrow_en = models.CharField(_("Home page: header line"), max_length=120, blank=True)
    hero_lead_en = models.CharField(_("Home page: title"), max_length=120, blank=True)
    hero_emphasis_en = models.CharField(_("Home page: highlight"), max_length=120, blank=True)
    hero_note_en = models.CharField(_("Home page: note below the image"), max_length=160, blank=True)
    values_en = StreamField([("value", ValueBlock())], blank=True, verbose_name=_("Values (home page)"))
    about_en = StreamField([("section", SectionBlock())], blank=True, verbose_name=_("About me"))

    edit_handler = language_tabs(
        [
            MultiFieldPanel([FieldPanel("specialty"), FieldPanel("headline"), FieldPanel("intro")], _("Practice")),
            MultiFieldPanel(
                [
                    FieldPanel("hero_eyebrow"),
                    FieldPanel("hero_lead"),
                    FieldPanel("hero_emphasis"),
                    FieldPanel("hero_note"),
                ],
                _("Home page"),
            ),
            FieldPanel("values"),
            FieldPanel("about"),
        ],
        [
            MultiFieldPanel(
                [FieldPanel("specialty_en"), FieldPanel("headline_en"), FieldPanel("intro_en")], _("Practice")
            ),
            MultiFieldPanel(
                [
                    FieldPanel("hero_eyebrow_en"),
                    FieldPanel("hero_lead_en"),
                    FieldPanel("hero_emphasis_en"),
                    FieldPanel("hero_note_en"),
                ],
                _("Home page"),
            ),
            FieldPanel("values_en"),
            FieldPanel("about_en"),
        ],
        [FieldPanel("hero_image"), FieldPanel("portrait"), FieldPanel("gallery")],
    )

    class Meta:
        verbose_name = _("Website content")


@register_setting(icon="mail")
class PracticeContact(BaseGenericSetting):
    location_label = models.CharField(_("Location name"), max_length=160, blank=True)
    address = models.CharField(_("Address"), max_length=200, blank=True)
    address_verified = models.BooleanField(_("Address checked (show map links)"), default=False)
    place_id = models.CharField(_("Google Place ID (optional)"), max_length=200, blank=True)
    phone = models.CharField(_("Phone"), max_length=40, blank=True)
    phone_notice = models.CharField(_("Phone note"), max_length=200, blank=True)
    email = models.EmailField(_("E-mail"), blank=True)
    telephone_hours = models.CharField(_("Phone hours"), max_length=200, blank=True)
    location_label_en = models.CharField(_("Location name"), max_length=160, blank=True)
    phone_notice_en = models.CharField(_("Phone note"), max_length=200, blank=True)
    telephone_hours_en = models.CharField(_("Phone hours"), max_length=200, blank=True)

    edit_handler = language_tabs(
        [
            FieldPanel("location_label"),
            FieldPanel("address"),
            FieldPanel("address_verified"),
            FieldPanel("place_id"),
            FieldPanel("phone"),
            FieldPanel("phone_notice"),
            FieldPanel("email"),
            FieldPanel("telephone_hours"),
        ],
        [FieldPanel("location_label_en"), FieldPanel("phone_notice_en"), FieldPanel("telephone_hours_en")],
    )

    class Meta:
        verbose_name = _("Contact")


FIRST_VISIT_HINT = (
    "Bitte kommen Sie zu Ihrem ersten Termin 15 Minuten früher. Bringen Sie Ihre Versichertenkarte, "
    "einen aktuellen Medikamentenplan und vorhandene Befunde mit. Den Anamnesebogen können Sie vorab "
    "herunterladen, ausdrucken und ausgefüllt mitbringen oder in der Praxis ausfüllen. Bitte senden "
    "Sie den ausgefüllten Bogen nicht per E-Mail."
)
FORM_MAX_BYTES = 5 * 1024 * 1024


@register_setting(icon="clipboard-list")
class FirstVisit(BaseGenericSetting):
    """Hint and blank questionnaire for new patients. The website never receives filled-in forms."""

    hint = models.TextField(_("Hint for the first visit"), default=FIRST_VISIT_HINT)
    form_document = models.ForeignKey(
        "wagtaildocs.Document",
        verbose_name=_("Blank medical history form (PDF)"),
        help_text=_(
            "Only a blank form without patient data, PDF up to 5 MB. Patients print it and bring it filled in."
        ),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    form_label = models.CharField(_("Form name"), max_length=80, default="Anamnesebogen (PDF)")
    hint_en = models.TextField(_("Hint for the first visit"), blank=True)
    form_label_en = models.CharField(_("Form name"), max_length=80, blank=True)

    edit_handler = language_tabs(
        [FieldPanel("hint"), FieldPanel("form_document"), FieldPanel("form_label")],
        [FieldPanel("hint_en"), FieldPanel("form_label_en")],
    )

    def clean(self):
        document = self.form_document
        if document is None:
            return
        if document.file_extension.lower() != "pdf":
            raise ValidationError({"form_document": _("Please choose a PDF document.")})
        if (document.get_file_size() or 0) > FORM_MAX_BYTES:
            raise ValidationError({"form_document": _("The PDF may be at most 5 MB.")})

    class Meta:
        verbose_name = _("First visit")


@register_setting(icon="view")
class Appearance(BaseGenericSetting):
    class Palette(models.TextChoices):
        WALDGRUEN = "waldgruen", _("Forest green")
        PFLAUME = "pflaume", _("Plum")
        STAHLBLAU = "stahlblau", _("Steel blue")
        CUSTOM = "custom", _("Custom colour")

    palette = models.CharField(_("Colour palette"), max_length=20, choices=Palette.choices, default=Palette.WALDGRUEN)
    custom_primary = models.CharField(_("Custom colour (hex, e.g. #356653)"), max_length=7, default="#356653")

    def clean(self):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", self.custom_primary or ""):
            raise ValidationError({"custom_primary": _("Please enter a colour in the format #RRGGBB.")})

    class Meta:
        verbose_name = _("Appearance")


class FaqItem(models.Model):
    question = models.CharField(_("Question"), max_length=200)
    answer = models.TextField(_("Answer"))
    sort_order = models.PositiveSmallIntegerField(_("Order"), default=0)
    question_en = models.CharField(_("Question"), max_length=200, blank=True)
    answer_en = models.TextField(_("Answer"), blank=True)

    edit_handler = language_tabs(
        [FieldPanel("question"), FieldPanel("answer")],
        [FieldPanel("question_en"), FieldPanel("answer_en")],
        [FieldPanel("sort_order")],
    )

    class Meta:
        verbose_name = _("FAQ entry")
        verbose_name_plural = _("FAQ")
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.question


class LegalPage(models.Model):
    class Slug(models.TextChoices):
        IMPRESSUM = "impressum", _("Legal notice")
        DATENSCHUTZ = "datenschutz", _("Privacy policy")
        PATIENTENDATENSCHUTZ = "patientendatenschutz", _("Privacy information for patients")
        BARRIEREFREIHEIT = "barrierefreiheit", _("Accessibility")

    slug = models.CharField(_("Page"), max_length=40, choices=Slug.choices, unique=True)
    title = models.CharField(_("Title"), max_length=160)
    intro = models.TextField(_("Introduction"), blank=True)
    sections = StreamField([("section", LegalSectionBlock())], blank=True, verbose_name=_("Sections"))
    reviewed_at = models.DateField(
        _("Reviewed by the practice on"),
        null=True,
        blank=True,
        help_text=_(
            "Enter only when every placeholder is replaced and the text has been reviewed (e.g. with legal "
            "advice or the medical association). Without a date the website shows “Draft” and the "
            "production start is blocked."
        ),
    )
    reviewed_by = models.CharField(_("Reviewed by"), max_length=160, blank=True)
    updated_at = models.DateTimeField(_("Changed on"), auto_now=True)
    title_en = models.CharField(_("Title"), max_length=160, blank=True)
    intro_en = models.TextField(_("Introduction"), blank=True)
    sections_en = StreamField([("section", LegalSectionBlock())], blank=True, verbose_name=_("Sections"))

    edit_handler = TabbedInterface(
        [
            ObjectList(
                [
                    FieldPanel("slug"),
                    FieldPanel("title"),
                    FieldPanel("intro"),
                    FieldPanel("sections"),
                    MultiFieldPanel([FieldPanel("reviewed_at"), FieldPanel("reviewed_by")], _("Review")),
                ],
                heading=_("German"),
            ),
            ObjectList(
                [
                    HelpPanel(
                        content=_(
                            "Optional translation for information; the German version is binding. "
                            "English visitors see it only when title and sections are filled, "
                            "otherwise the German page."
                        )
                    ),
                    FieldPanel("title_en"),
                    FieldPanel("intro_en"),
                    FieldPanel("sections_en"),
                ],
                heading=_("English"),
            ),
        ]
    )

    @property
    def placeholders_left(self) -> bool:
        """True while a template placeholder like "[ergänzen …]" is still in the text."""
        texts = [self.title, self.intro] + [
            f"{block.value['heading']} {block.value['text']}" for block in self.sections
        ]
        return any(PLACEHOLDER.search(text) for text in texts)

    @classmethod
    def notice_version(cls) -> str:
        """Identifies the Datenschutzerklärung a patient was shown (last change), e.g.
        "datenschutz@2026-12-22T10:15"; "vorlage" while only the built-in draft exists."""
        page = cls.objects.filter(slug=cls.Slug.DATENSCHUTZ).only("updated_at").first()
        if page is None:
            return "vorlage"
        return f"datenschutz@{timezone.localtime(page.updated_at):%Y-%m-%dT%H:%M}"

    class Meta:
        verbose_name = _("Legal page")
        verbose_name_plural = _("Legal pages")
        ordering = ["slug"]

    def __str__(self):
        return self.get_slug_display()
