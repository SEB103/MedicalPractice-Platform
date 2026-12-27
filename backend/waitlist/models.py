from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.utils.translation import gettext_lazy as _


class WaitlistEntry(models.Model):
    """A patient wants to hear about free times of one appointment type in a period."""

    patient = models.ForeignKey(
        "patients.Patient", verbose_name=_("Patient"), on_delete=models.CASCADE, related_name="waitlist"
    )
    service = models.ForeignKey(
        "practice.Service", verbose_name=_("Appointment type"), on_delete=models.CASCADE, related_name="+"
    )
    date_from = models.DateField(_("From"))
    date_to = models.DateField(_("Until"))
    created_at = models.DateTimeField(_("Created on"), auto_now_add=True)
    # Empty while the patient is waiting; "wait further" empties it again.
    notified_at = models.DateTimeField(_("Told about a free time on"), null=True, blank=True)
    # Free times the website showed when the patient decided to wait: no e-mail about these.
    known_starts = ArrayField(models.DateTimeField(), default=list, blank=True, editable=False)

    class Meta:
        verbose_name = _("Waiting list entry")
        verbose_name_plural = _("Waiting list")
        ordering = ["created_at", "pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(date_to__gte=models.F("date_from")), name="waitlist_valid_period")
        ]
        indexes = [models.Index(fields=["service", "notified_at"])]

    def __str__(self):
        return f"Warteliste #{self.pk}"
