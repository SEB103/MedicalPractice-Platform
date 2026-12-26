from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """Login account. A patient's personal data lives in ``patients.Patient``, not here."""

    email = models.EmailField(_("E-mail"), max_length=254, unique=True)
    first_name = models.CharField(_("First name"), max_length=100, blank=True)
    last_name = models.CharField(_("Last name"), max_length=100, blank=True)
    is_active = models.BooleanField(_("Active"), default=True)
    is_staff = models.BooleanField(_("Django admin access"), default=False)
    date_joined = models.DateTimeField(_("Registered on"), default=timezone.now)
    email_verified_at = models.DateTimeField(_("E-mail confirmed on"), null=True, blank=True)
    # Language of e-mails and calendar files for this account; follows the website language the
    # patient last used (registration, invitation, login, language switch).
    language = models.CharField(_("Language"), max_length=8, choices=settings.LANGUAGES, default="de")

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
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
        ADMIN = "admin", _("Administration")
        API = "api", _("Website")

    created_at = models.DateTimeField(_("Date and time"), default=timezone.now, db_index=True)
    identifier_hash = models.CharField(max_length=64, db_index=True)
    ip = models.GenericIPAddressField(_("IP address"), null=True, blank=True)
    user = models.ForeignKey(
        "accounts.User",
        verbose_name=_("User"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    succeeded = models.BooleanField(_("Successful"), default=False)
    channel = models.CharField(_("Access"), max_length=10, choices=Channel.choices)

    class Meta:
        verbose_name = _("Login attempt")
        verbose_name_plural = _("Login attempts")
        ordering = ["-created_at"]
