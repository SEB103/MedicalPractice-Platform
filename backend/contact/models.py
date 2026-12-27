"""Messages from the contact form of the website and the settings of the form."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting

from cms.models import LegalPage

MESSAGE_MAX_LENGTH = 2000
RETENTION_DAYS = 90


def _privacy_policy_covers_form() -> bool:
    page = LegalPage.objects.filter(slug=LegalPage.Slug.DATENSCHUTZ).first()
    if page is None or page.reviewed_at is None:
        return False
    return any(
        "kontaktformular" in f"{block.value['heading']} {block.value['text']}".lower() for block in page.sections
    )


@register_setting(icon="mail")
class ContactSettings(BaseGenericSetting):
    enabled = models.BooleanField(
        _("Contact form on the website"),
        default=False,
        help_text=_(
            "Visitors can write to the practice on the contact page. Before you switch it on, the privacy policy "
            "needs a section about the contact form (“Kontaktformular”) and the date of its review."
        ),
    )
    retention_days = models.PositiveSmallIntegerField(
        _("Delete messages after (days)"),
        default=RETENTION_DAYS,
        validators=[MinValueValidator(1), MaxValueValidator(365)],
        help_text=_("Counted from the day a message is marked as done. Name the same period in the privacy policy."),
    )

    def clean(self):
        if self.enabled and not _privacy_policy_covers_form():
            raise ValidationError(
                {
                    "enabled": _(
                        "First add a section about the contact form (“Kontaktformular”) to the privacy policy and "
                        "enter the date of its review (Website → Legal pages)."
                    )
                }
            )

    class Meta:
        verbose_name = _("Contact form")


class ContactMessage(models.Model):
    class Topic(models.TextChoices):
        ORGANISATION = "organisation", _("Organisational question")
        APPOINTMENT = "appointment", _("Appointment")
        PRESCRIPTION = "prescription", _("Prescription or referral (please call back)")
        OTHER = "other", _("Other")

    name = models.CharField(_("Name"), max_length=120)
    email = models.EmailField(_("E-mail"), blank=True)
    phone = models.CharField(_("Phone"), max_length=40, blank=True)
    topic = models.CharField(_("Topic"), max_length=20, choices=Topic.choices)
    message = models.TextField(_("Message"), max_length=MESSAGE_MAX_LENGTH, blank=True)
    created_at = models.DateTimeField(_("Received"), default=timezone.now)
    handled_at = models.DateTimeField(_("Done on"), null=True, blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("Done by"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        verbose_name = _("Message")
        verbose_name_plural = _("Messages")
        ordering = [models.F("handled_at").desc(nulls_first=True), "-created_at", "-pk"]
        # Nobody writes or edits messages in the admin: staff only read them and mark them as done.
        default_permissions = ("view", "delete")
        permissions = [("handle_contactmessage", "Can mark messages as done")]

    @property
    def status_tone(self) -> str:
        return "success" if self.handled_at else "warning"

    @property
    def status_label(self):
        return _("Done") if self.handled_at else _("Not done yet")

    def __str__(self):
        # Used as label in logs and admin breadcrumbs: never expose personal data here.
        return f"Message #{self.pk}"
