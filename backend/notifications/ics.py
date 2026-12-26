"""Calendar files (RFC 5545) for patients: one event per appointment chain, no personal data.

A moved appointment keeps the event id of the first appointment in its ``replaces`` chain, so a
calendar updates the existing entry; a cancellation uses the same id with ``METHOD:CANCEL``.
"""

from datetime import UTC, datetime
from typing import Literal
from urllib.parse import urlparse

from django.conf import settings

from appointments.models import Appointment
from cms.models import PracticeContact
from config.site import site_url
from texts.catalog import t

Method = Literal["PUBLISH", "CANCEL"]

ICS_METHOD: dict[str, Method] = {
    "appointment_confirmed": "PUBLISH",
    "appointment_booked": "PUBLISH",
    "appointment_rescheduled": "PUBLISH",
    "appointment_reminder": "PUBLISH",
    "appointment_cancelled": "CANCEL",
    "appointment_cancelled_by_patient": "CANCEL",
}
FILENAME = "termin.ics"


def method_for(kind: str, appointment: Appointment) -> Method | None:
    """A declined move removes the entry of the old appointment only if that is cancelled, too."""
    if kind == "appointment_declined":
        old = appointment.replaces
        return "CANCEL" if old and old.status == Appointment.Status.CANCELLED else None
    return ICS_METHOD.get(kind)


def chain_root(appointment: Appointment) -> Appointment:
    root, seen = appointment, set()
    while root.replaces_id and root.pk not in seen:
        seen.add(root.pk)
        root = root.replaces
    return root


def event_uid(appointment: Appointment) -> str:
    host = urlparse(settings.FRONTEND_BASE_URL).hostname or "localhost"
    return f"appointment-{chain_root(appointment).pk}@{host}"


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    """Split lines longer than 75 octets; continuation lines start with a space."""
    parts, current = [], b""
    for char in line:
        encoded = char.encode()
        if len(current) + len(encoded) > (75 if not parts else 74):
            parts.append(current.decode())
            current = b""
        current += encoded
    parts.append(current.decode())
    return "\r\n ".join(parts)


def _utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def calendar_file(appointment: Appointment, *, method: Method, now: datetime, language: str) -> str:
    contact = PracticeContact.load()
    description = t("calendar.appointments", language, url=site_url("/patient/appointments"))
    if contact.phone:
        description = t("calendar.phone", language, phone=contact.phone) + "\n" + description
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//MedicalPractice//Termine//DE",
        "CALSCALE:GREGORIAN",
        f"METHOD:{method}",
        "BEGIN:VEVENT",
        f"UID:{event_uid(appointment)}",
        f"DTSTAMP:{_utc(now)}",
        f"SEQUENCE:{int(now.timestamp())}",
        f"DTSTART:{_utc(appointment.start)}",
        f"DTEND:{_utc(appointment.end)}",
        f"SUMMARY:{_escape(t('calendar.summary', language, practice=settings.PRACTICE_NAME))}",
        f"DESCRIPTION:{_escape(description)}",
    ]
    if contact.address:
        lines.append(f"LOCATION:{_escape(contact.address)}")
    lines += [f"STATUS:{'CANCELLED' if method == 'CANCEL' else 'CONFIRMED'}", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(_fold(line) for line in lines) + "\r\n"
