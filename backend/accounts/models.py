from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """Login account. A patient's personal data lives in ``patients.Patient``, not here."""

    email = models.EmailField("E-Mail", max_length=254, unique=True)
    first_name = models.CharField("Vorname", max_length=100, blank=True)
    last_name = models.CharField("Nachname", max_length=100, blank=True)
    is_active = models.BooleanField("Aktiv", default=True)
    is_staff = models.BooleanField("Zugang Django-Admin", default=False)
    date_joined = models.DateTimeField("Registriert am", default=timezone.now)
    email_verified_at = models.DateTimeField("E-Mail bestätigt am", null=True, blank=True)
    # Language of e-mails and calendar files for this account; follows the website language the
    # patient last used (registration, invitation, login, language switch).
    language = models.CharField("Sprache", max_length=8, choices=settings.LANGUAGES, default="de")

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "Benutzer"
        verbose_name_plural = "Benutzer"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

    def get_short_name(self):
        return self.first_name or self.email

    def __str__(self):
        return self.email


class LoginAttempt(models.Model):
    """One login attempt (website or admin). Stores a keyed hash instead of the typed e-mail."""

    class Channel(models.TextChoices):
        ADMIN = "admin", "Verwaltung"
        API = "api", "Website"

    created_at = models.DateTimeField("Zeitpunkt", default=timezone.now, db_index=True)
    identifier_hash = models.CharField(max_length=64, db_index=True)
    ip = models.GenericIPAddressField("IP-Adresse", null=True, blank=True)
    user = models.ForeignKey(
        "accounts.User", verbose_name="Benutzer", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+",
    )
    succeeded = models.BooleanField("Erfolgreich", default=False)
    channel = models.CharField("Zugang", max_length=10, choices=Channel.choices)

    class Meta:
        verbose_name = "Anmeldeversuch"
        verbose_name_plural = "Anmeldeversuche"
        ordering = ["-created_at"]
