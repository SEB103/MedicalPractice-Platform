from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel, HelpPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting

from . import secrets
from .forms import MessageSettingsForm


class NewsSeen(models.Model):
    """When a staff member last opened the admin "Neuigkeiten" list."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    seen_at = models.DateTimeField()

    def __str__(self) -> str:
        return _("News seen #%(user)s") % {"user": self.user_id}


@register_setting(icon="mail")
class MessageSettings(BaseGenericSetting):
    """From which mailbox the website writes, and which messages it sends at all.

    E-mails about the account itself (confirm the address, new password) cannot be switched off:
    without them patients could not get into their account.
    """

    class Provider(models.TextChoices):
        SERVER = "server", _("Mailbox of the server (entered by the technical administrator)")
        GOOGLE = "google", _("Google Workspace")
        MICROSOFT = "microsoft", _("Microsoft 365")
        OTHER = "other", _("Another provider")

    class Security(models.TextChoices):
        STARTTLS = "starttls", _("STARTTLS, port 587")
        SSL = "ssl", _("SSL/TLS, port 465")

    PRESETS = {Provider.GOOGLE: "smtp.gmail.com", Provider.MICROSOFT: "smtp.office365.com"}
    PORTS = {Security.STARTTLS: 587, Security.SSL: 465}

    provider = models.CharField(_("Mailbox"), max_length=20, choices=Provider.choices, default=Provider.SERVER)
    from_address = models.EmailField(
        _("Sender address"), blank=True, help_text=_("Patients see this address and can answer to it.")
    )
    username = models.CharField(_("User name"), max_length=200, blank=True, help_text=_("Empty = the sender address."))
    host = models.CharField(
        _("Mail server (SMTP)"),
        max_length=200,
        blank=True,
        help_text=_("Only for “Another provider”; you find it in the help pages of your provider."),
    )
    security = models.CharField(
        _("Connection"),
        max_length=10,
        choices=Security.choices,
        default=Security.STARTTLS,
        help_text=_("Only for “Another provider”."),
    )
    password_encrypted = models.TextField(blank=True, editable=False)

    decision_emails = models.BooleanField(
        _("E-mails about decisions"),
        default=True,
        help_text=_(
            "Registration approved or rejected; appointment confirmed, declined, moved or cancelled. "
            "Switched off, these patients appear in the call list."
        ),
    )
    waitlist_emails = models.BooleanField(
        _("E-mails to the waiting list"),
        default=True,
        help_text=_("Switched off, the call list shows whom to call when a time becomes free."),
    )
    reminder_emails = models.BooleanField(
        _("Appointment reminders by e-mail"),
        default=True,
        help_text=_("Only to patients who have expressly agreed to it."),
    )
    reminder_calls = models.BooleanField(
        _("Appointment reminders by phone or SMS"),
        default=False,
        help_text=_(
            "The call list shows whom to remind on the last working day before. Only patients who have expressly "
            "agreed to it and get no reminder by e-mail."
        ),
    )

    base_form_class = MessageSettingsForm
    panels = [
        MultiFieldPanel(
            [
                FieldPanel("provider"),
                FieldPanel("from_address"),
                FieldPanel("username"),
                FieldPanel("new_password"),
                FieldPanel("host"),
                FieldPanel("security"),
                HelpPanel(template="notifications/admin/test_mail_panel.html"),
            ],
            heading=_("Which mailbox sends the e-mails?"),
        ),
        MultiFieldPanel(
            [
                FieldPanel("decision_emails"),
                FieldPanel("waitlist_emails"),
                FieldPanel("reminder_emails"),
                FieldPanel("reminder_calls"),
            ],
            heading=_("Which messages do patients get?"),
        ),
    ]

    class Meta:
        verbose_name = _("Messages and reminders")

    def server(self) -> tuple[str, int, bool]:
        """Host, port and whether the connection is encrypted from the start (SSL) or by STARTTLS."""
        if self.provider == self.Provider.OTHER:
            return self.host, self.PORTS[self.security], self.security == self.Security.SSL
        return self.PRESETS[self.provider], self.PORTS[self.Security.STARTTLS], False

    def set_password(self, value: str) -> None:
        self.password_encrypted = secrets.encrypt(value)

    def password(self) -> str:
        return secrets.decrypt(self.password_encrypted)


class CallTask(models.Model):
    """A patient the practice has to call because no e-mail told them about a decision.

    Reminder calls are not stored here: they follow from the appointments (``notifications.calls``).
    """

    patient = models.ForeignKey("patients.Patient", on_delete=models.CASCADE, related_name="calls")
    appointment = models.ForeignKey("appointments.Appointment", null=True, blank=True, on_delete=models.CASCADE)
    kind = models.CharField(max_length=40)
    start = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    done_at = models.DateTimeField(null=True, blank=True)
    done_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        verbose_name = _("Call")
        verbose_name_plural = _("Call list")
        ordering = ["created_at", "pk"]
        default_permissions = ()
        permissions = [("handle_calltask", "Can work on the call list")]

    def __str__(self):
        return f"Call #{self.pk}"  # used in logs: never expose personal data here
