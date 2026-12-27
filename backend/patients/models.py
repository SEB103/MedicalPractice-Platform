from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Patient(models.Model):
    """A patient of the practice; may exist without a website account (see ADR 0001).

    Deliberately stores no medical data and no free-text notes.
    """

    class Status(models.TextChoices):
        PENDING = "pending", _("Approval pending")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        BLOCKED = "blocked", _("Blocked")

    class Source(models.TextChoices):
        WEBSITE = "website", _("Registration via the website")
        PRACTICE = "practice", _("Created by the practice")

    first_name = models.CharField(_("First name"), max_length=100)
    last_name = models.CharField(_("Last name"), max_length=100)
    birth_date = models.DateField(_("Date of birth"))
    email = models.EmailField(_("E-mail"), blank=True)
    phone = models.CharField(_("Phone"), max_length=40, blank=True)
    street = models.CharField(_("Street and number"), max_length=200, blank=True)
    postal_code = models.CharField(_("Postcode"), max_length=10, blank=True)
    city = models.CharField(_("City"), max_length=100, blank=True)

    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.PENDING)
    source = models.CharField(_("Source"), max_length=20, choices=Source.choices)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("Website account"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="patient",
    )

    created_at = models.DateTimeField(_("Created on"), auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(_("Approved on"), null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    account_linked_at = models.DateTimeField(_("Account linked on"), null=True, blank=True)
    invited_at = models.DateTimeField(_("Invited to the website on"), null=True, blank=True)
    # Change both only with services.set_reminders(): reminders need a consent that can be proved.
    reminders_enabled = models.BooleanField(
        _("Appointment reminders by e-mail"),
        default=False,
        help_text=_("Only tick this if the patient has expressly agreed. The date is saved as proof."),
    )
    reminders_consent_at = models.DateTimeField(_("Consent to reminders given on"), null=True, blank=True)
    phone_reminders_enabled = models.BooleanField(
        _("Appointment reminders by phone or SMS"),
        default=False,
        help_text=_("Only tick this if the patient has expressly agreed. The date is saved as proof."),
    )
    phone_reminders_consent_at = models.DateTimeField(
        _("Consent to reminders by phone or SMS given on"), null=True, blank=True
    )
    privacy_noticed_at = models.DateTimeField(_("Privacy notice acknowledged on"), null=True, blank=True)
    privacy_notice_version = models.CharField(_("Privacy notice version"), max_length=40, blank=True)

    class Meta:
        verbose_name = _("Patient")
        verbose_name_plural = _("Patients")
        indexes = [models.Index(Lower("last_name"), "birth_date", name="patients_name_birth_idx")]
        permissions = [
            ("approve_patient", _("Can approve, reject and link patients")),
            ("block_patient", _("Can block patients")),
            ("export_patient", _("Can create a patient's data export")),
            ("erase_patient", _("Can delete a patient with all data")),
        ]

    @property
    def first_visit(self) -> bool:
        """A website registration that has not yet attended a confirmed appointment: it gets the
        first-visit hint. Patients the practice entered itself are known to the practice."""
        if self.source != self.Source.WEBSITE:
            return False
        return not self.appointments.filter(status="confirmed", start__lt=timezone.now()).exists()

    @property
    def status_tone(self) -> str:
        """Colour of the status badge in the admin."""
        return {"approved": "success", "pending": "warning"}.get(self.status, "danger")

    def __str__(self):
        # Used as label in logs and admin breadcrumbs: never expose personal data here.
        return f"Patient #{self.pk}"
