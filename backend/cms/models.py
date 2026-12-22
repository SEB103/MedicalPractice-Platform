"""Editable public website content. Empty fields fall back to the prototype texts in the frontend."""

import re

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting
from wagtail.fields import StreamField

from .blocks import GalleryImageBlock, LegalSectionBlock, SectionBlock, ValueBlock

PLACEHOLDER = re.compile(r"\[[^\]]*(ergänzen|eintragen|prüfen)[^\]]*\]", re.IGNORECASE)
IMAGE_FK = dict(null=True, blank=True, on_delete=models.SET_NULL, related_name="+")


@register_setting(icon="home")
class SiteContent(BaseGenericSetting):
    specialty = models.CharField("Fachrichtung", max_length=120, blank=True)
    headline = models.CharField("Leitsatz", max_length=160, blank=True)
    intro = models.TextField("Einleitung (Startseite)", blank=True)
    hero_eyebrow = models.CharField("Startseite: Kopfzeile", max_length=120, blank=True)
    hero_lead = models.CharField("Startseite: Titel", max_length=120, blank=True)
    hero_emphasis = models.CharField("Startseite: Hervorhebung", max_length=120, blank=True)
    hero_note = models.CharField("Startseite: Hinweis unter dem Bild", max_length=160, blank=True)
    hero_image = models.ForeignKey("wagtailimages.Image", verbose_name="Startseite: Bild", **IMAGE_FK)
    portrait = models.ForeignKey("wagtailimages.Image", verbose_name="Porträt (Über mich)", **IMAGE_FK)
    values = StreamField([("value", ValueBlock())], blank=True, verbose_name="Werte (Startseite)")
    about = StreamField([("section", SectionBlock())], blank=True, verbose_name="Über mich")
    gallery = StreamField([("image", GalleryImageBlock())], blank=True, verbose_name="Praxisbilder")

    panels = [
        MultiFieldPanel([FieldPanel("specialty"), FieldPanel("headline"), FieldPanel("intro")], "Praxis"),
        MultiFieldPanel(
            [
                FieldPanel("hero_eyebrow"),
                FieldPanel("hero_lead"),
                FieldPanel("hero_emphasis"),
                FieldPanel("hero_note"),
                FieldPanel("hero_image"),
            ],
            "Startseite",
        ),
        FieldPanel("values"),
        FieldPanel("portrait"),
        FieldPanel("about"),
        FieldPanel("gallery"),
    ]

    class Meta:
        verbose_name = "Website-Inhalte"


@register_setting(icon="mail")
class PracticeContact(BaseGenericSetting):
    location_label = models.CharField("Standortbezeichnung", max_length=160, blank=True)
    address = models.CharField("Adresse", max_length=200, blank=True)
    address_verified = models.BooleanField(
        "Adresse geprüft (Kartenlinks anzeigen)", default=False
    )
    place_id = models.CharField("Google Place ID (optional)", max_length=200, blank=True)
    phone = models.CharField("Telefon", max_length=40, blank=True)
    phone_notice = models.CharField("Hinweis zum Telefon", max_length=200, blank=True)
    email = models.EmailField("E-Mail", blank=True)
    telephone_hours = models.CharField("Telefonzeiten", max_length=200, blank=True)

    class Meta:
        verbose_name = "Kontakt"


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

    hint = models.TextField("Hinweis für den ersten Besuch", default=FIRST_VISIT_HINT)
    form_document = models.ForeignKey(
        "wagtaildocs.Document",
        verbose_name="Leerer Anamnesebogen (PDF)",
        help_text="Nur ein leeres Formular ohne Patientendaten, PDF bis 5 MB. Patienten drucken es aus "
        "und bringen es ausgefüllt mit.",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    form_label = models.CharField("Bezeichnung des Formulars", max_length=80, default="Anamnesebogen (PDF)")

    panels = [FieldPanel("hint"), FieldPanel("form_document"), FieldPanel("form_label")]

    def clean(self):
        document = self.form_document
        if document is None:
            return
        if document.file_extension.lower() != "pdf":
            raise ValidationError({"form_document": "Bitte ein PDF-Dokument auswählen."})
        if (document.get_file_size() or 0) > FORM_MAX_BYTES:
            raise ValidationError({"form_document": "Das PDF darf höchstens 5 MB groß sein."})

    class Meta:
        verbose_name = "Erstbesuch"


@register_setting(icon="view")
class Appearance(BaseGenericSetting):
    class Palette(models.TextChoices):
        WALDGRUEN = "waldgruen", "Waldgrün"
        PFLAUME = "pflaume", "Pflaume"
        STAHLBLAU = "stahlblau", "Stahlblau"
        CUSTOM = "custom", "Eigene Farbe"

    palette = models.CharField("Farbpalette", max_length=20, choices=Palette.choices, default=Palette.WALDGRUEN)
    custom_primary = models.CharField(
        "Eigene Farbe (HEX, z. B. #356653)", max_length=7, default="#356653"
    )

    def clean(self):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", self.custom_primary or ""):
            raise ValidationError({"custom_primary": "Bitte eine Farbe im Format #RRGGBB angeben."})

    class Meta:
        verbose_name = "Erscheinungsbild"


class FaqItem(models.Model):
    question = models.CharField("Frage", max_length=200)
    answer = models.TextField("Antwort")
    sort_order = models.PositiveSmallIntegerField("Reihenfolge", default=0)

    class Meta:
        verbose_name = "FAQ-Eintrag"
        verbose_name_plural = "FAQ"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.question


class LegalPage(models.Model):
    class Slug(models.TextChoices):
        IMPRESSUM = "impressum", "Impressum"
        DATENSCHUTZ = "datenschutz", "Datenschutz"
        PATIENTENDATENSCHUTZ = "patientendatenschutz", "Patienteninformation zum Datenschutz"
        BARRIEREFREIHEIT = "barrierefreiheit", "Barrierefreiheit"

    slug = models.CharField("Seite", max_length=40, choices=Slug.choices, unique=True)
    title = models.CharField("Titel", max_length=160)
    intro = models.TextField("Einleitung", blank=True)
    sections = StreamField([("section", LegalSectionBlock())], blank=True, verbose_name="Abschnitte")
    reviewed_at = models.DateField(
        "Von der Praxis geprüft am",
        null=True,
        blank=True,
        help_text="Erst eintragen, wenn alle Platzhalter ersetzt und der Text (z. B. mit Rechtsberatung "
        "oder Ärztekammer) geprüft ist. Ohne Datum zeigt die Website „Entwurf“ und der "
        "Produktionsstart wird blockiert.",
    )
    reviewed_by = models.CharField("Geprüft von", max_length=160, blank=True)
    updated_at = models.DateTimeField("Geändert am", auto_now=True)

    panels = [
        FieldPanel("slug"),
        FieldPanel("title"),
        FieldPanel("intro"),
        FieldPanel("sections"),
        MultiFieldPanel([FieldPanel("reviewed_at"), FieldPanel("reviewed_by")], "Freigabe"),
    ]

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
        verbose_name = "Rechtliche Seite"
        verbose_name_plural = "Rechtliche Seiten"
        ordering = ["slug"]

    def __str__(self):
        return self.get_slug_display()
