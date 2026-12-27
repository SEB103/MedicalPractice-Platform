from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

ACTIVE_STATUSES = ("requested", "confirmed", "blocked")


class TsTzRange(models.Func):
    function = "TSTZRANGE"
    output_field = DateTimeRangeField()


class Appointment(models.Model):
    """One booked, requested or blocked time span. ``occupied_until`` includes the pause after it."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Appointment requested")
        CONFIRMED = "confirmed", _("Appointment confirmed")
        DECLINED = "declined", _("Appointment declined")
        CANCELLED = "cancelled", _("Appointment cancelled")
        NO_SHOW = "no_show", _("No-show")
        BLOCKED = "blocked", _("Time blocked")

    patient = models.ForeignKey(
        "patients.Patient",
        verbose_name=_("Patient"),
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    service = models.ForeignKey(
        "practice.Service", verbose_name=_("Appointment type"), null=True, blank=True, on_delete=models.PROTECT
    )
    start = models.DateTimeField(_("Start"))
    end = models.DateTimeField(_("End"))
    occupied_until = models.DateTimeField(_("Occupied until"))
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices)
    decline_reason = models.CharField(_("Note to the patient"), max_length=200, blank=True)
    replaces = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="replaced_by")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    # For the statistics: how the appointment was first booked, and whether another time took its place.
    booked_online = models.BooleanField(_("Booked on the website"), default=False)
    moved = models.BooleanField(_("Moved to another time"), default=False)
    reminder_sent_at = models.DateTimeField(_("Reminder sent on"), null=True, blank=True)
    reminder_called_at = models.DateTimeField(_("Reminded by phone or SMS on"), null=True, blank=True)
    created_at = models.DateTimeField(_("Created on"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Changed on"), auto_now=True)

    class Meta:
        verbose_name = _("Appointment")
        verbose_name_plural = _("Appointments")
        ordering = ["start"]
        permissions = [("view_statistics", "Can view the statistics report")]
        constraints = [
            ExclusionConstraint(
                name="appointments_no_overlap",
                expressions=[(TsTzRange("start", "occupied_until"), RangeOperators.OVERLAPS)],
                condition=models.Q(status__in=ACTIVE_STATUSES),
            ),
            models.CheckConstraint(
                condition=models.Q(end__gt=models.F("start"), occupied_until__gte=models.F("end")),
                name="appointments_valid_span",
            ),
        ]
        indexes = [models.Index(fields=["start"]), models.Index(fields=["status", "start"])]

    @property
    def kept_original(self) -> "Appointment | None":
        """For a request to move: the confirmed appointment that stays valid until the decision."""
        old = self.replaces
        return old if old and old.status == self.Status.CONFIRMED and old.start > timezone.now() else None

    @property
    def pending_move(self) -> "Appointment | None":
        """For a confirmed appointment ahead: the open request to move it."""
        now = timezone.now()
        if self.status != self.Status.CONFIRMED or self.start <= now:
            return None
        # .all() uses prefetched rows in lists.
        return next((a for a in self.replaced_by.all() if a.status == self.Status.REQUESTED and a.start > now), None)

    @property
    def display_status(self) -> str:
        now = timezone.now()
        if self.status == self.Status.CONFIRMED and self.end <= now:
            return "completed"
        if self.status == self.Status.REQUESTED and self.start <= now:
            return "expired"
        return self.status

    @property
    def status_tone(self) -> str:
        """Colour of the status badge in the admin."""
        return {
            "confirmed": "success",
            "completed": "success",
            "requested": "warning",
            "declined": "danger",
            "no_show": "danger",
        }.get(self.display_status, "neutral")

    @property
    def display_label(self) -> str:
        extra = {"completed": _("Appointment attended"), "expired": _("Request not confirmed")}
        return extra.get(self.display_status) or self.get_status_display()

    def __str__(self):
        return f"Termin #{self.pk}"
