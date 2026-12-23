"""Live notifications for staff in the Wagtail admin: open work and recent patient-side events.

Patient-side events are the Wagtail log entries the services write anyway, so nothing is stored twice.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.models import ModelLogEntry

from appointments.models import Appointment
from patients.models import Patient

from .models import NewsSeen

STAFF_PERMISSION = "appointments.view_appointment"
EVENT_KINDS = {
    "appointments.request": _("New appointment request"),
    "appointments.patient_cancel": _("Cancelled by patient"),
    "patients.register": _("New registration"),
    "patients.account_deleted": _("Account deleted"),
    "patients.invitation_accepted": _("Invitation accepted"),
}
FIRST_VISIT_WINDOW = timedelta(hours=24)
NEWS_LIMIT = 50


def open_requests() -> int:
    return Appointment.objects.filter(status=Appointment.Status.REQUESTED, start__gt=timezone.now()).count()


def pending_registrations() -> int:
    return Patient.objects.filter(status=Patient.Status.PENDING).count()


def patient_events(since: datetime | None = None):
    events = ModelLogEntry.objects.filter(action__in=EVENT_KINDS).order_by("-timestamp", "-pk")
    return events.filter(timestamp__gt=since) if since else events


def seen_at(user) -> datetime:
    seen = NewsSeen.objects.filter(user=user).values_list("seen_at", flat=True).first()
    return seen or timezone.now() - FIRST_VISIT_WINDOW


def mark_seen(user) -> None:
    NewsSeen.objects.update_or_create(user=user, defaults={"seen_at": timezone.now()})


def unseen_count(user) -> int:
    return patient_events(seen_at(user)).count()


def counts(user) -> dict:
    """Payload of the admin counts endpoint; the pop-up text carries no patient data."""
    latest = patient_events().first()
    return {
        "requests": open_requests(),
        "registrations": pending_registrations(),
        "unseen": unseen_count(user),
        "latest_event": latest.pk if latest else None,
        "latest_kind": str(EVENT_KINDS[latest.action]) if latest else None,
    }


@dataclass
class NewsEntry:
    label: str
    timestamp: datetime
    patient: str
    start: datetime | None
    url: str | None
    new: bool


def _name(patient: Patient | None) -> str:
    return f"{patient.last_name}, {patient.first_name}" if patient else ""


def news(user) -> list[NewsEntry]:
    """The latest patient-side events, newest first, with the records they point to."""
    since = seen_at(user)
    events = list(patient_events()[:NEWS_LIMIT])
    ids = {"appointments": set(), "patients": set()}
    for event in events:
        ids[event.action.split(".")[0]].add(int(event.object_id))
    appointments = Appointment.objects.select_related("patient").in_bulk(ids["appointments"])
    patients = Patient.objects.in_bulk(ids["patients"])

    entries = []
    for event in events:
        if event.action.startswith("patients."):
            patient = patients.get(int(event.object_id))
            if event.action == "patients.account_deleted":
                label = _("Website account deleted")
            elif event.action == "patients.invitation_accepted":
                label = _("Invitation accepted")
            else:
                label = _("Registration via the website") if patient else _("Registration (no longer exists)")
            url = reverse("patients:inspect", args=[patient.pk]) if patient else None
            start = None
        else:
            appointment = appointments.get(int(event.object_id))
            patient = appointment.patient if appointment else None
            if event.action == "appointments.patient_cancel":
                label = _("Cancelled by patient")
            elif appointment and appointment.replaces_id:
                label = _("Move requested")
            else:
                label = _("Appointment request")
            url = reverse("appointments:inspect", args=[appointment.pk]) if appointment else None
            start = timezone.localtime(appointment.start) if appointment else None
        entries.append(
            NewsEntry(label, timezone.localtime(event.timestamp), _name(patient), start, url, event.timestamp > since)
        )
    return entries
