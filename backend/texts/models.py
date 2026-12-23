from django.conf import settings
from django.db import models


class Text(models.Model):
    """One interface text in one language. English is the source; German is a translation.

    Rows come from ``i18n/catalog/<language>.json`` (``catalog.sync``); the practice may edit them
    in the admin, which marks them so that a newer catalog never overwrites the edit.
    """

    key = models.CharField("Schlüssel", max_length=200)
    section = models.CharField("Bereich", max_length=60, db_index=True, editable=False)
    language = models.CharField("Sprache", max_length=5, choices=settings.LANGUAGES)
    value = models.TextField("Text")
    edited_by_practice = models.BooleanField("Von der Praxis geändert", default=False, editable=False)
    updated_at = models.DateTimeField("Geändert am", auto_now=True)

    class Meta:
        verbose_name = "Text"
        verbose_name_plural = "Texte"
        ordering = ["key", "language"]
        constraints = [models.UniqueConstraint(fields=["key", "language"], name="texts_unique_key_language")]

    def save(self, *args, **kwargs):
        self.section = self.key.split(".", 1)[0]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.key} ({self.language})"
