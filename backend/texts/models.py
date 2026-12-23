from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Text(models.Model):
    """One interface text in one language. English is the source; German is a translation.

    Rows come from ``i18n/catalog/<language>.json`` (``catalog.sync``); the practice may edit them
    in the admin, which marks them so that a newer catalog never overwrites the edit.
    """

    key = models.CharField(_("Key"), max_length=200)
    section = models.CharField(_("Area"), max_length=60, db_index=True, editable=False)
    language = models.CharField(_("Language"), max_length=5, choices=settings.LANGUAGES)
    value = models.TextField(_("Text"))
    edited_by_practice = models.BooleanField(_("Changed by the practice"), default=False, editable=False)
    updated_at = models.DateTimeField(_("Changed on"), auto_now=True)

    class Meta:
        verbose_name = _("Text")
        verbose_name_plural = _("Texts")
        ordering = ["key", "language"]
        constraints = [models.UniqueConstraint(fields=["key", "language"], name="texts_unique_key_language")]

    def save(self, *args, **kwargs):
        self.section = self.key.split(".", 1)[0]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.key} ({self.language})"
