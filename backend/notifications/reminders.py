"""Reminder e-mails for confirmed appointments, sent by ``manage.py send_appointment_reminders``.

The command is meant to run every 15–60 minutes. Every run sends what is due and catches up on
reminders a stopped server missed; ``reminder_sent_at`` makes sure each appointment gets one at most.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from appointments.models import Appointment
from practice.models import ScheduleSettings

from .models import MessageSettings
from .services import log_failure, recipient, send_now

logger = logging.getLogger(__name__)

QUIET_BEFORE, QUIET_FROM = time(8), time(20)  # no e-mails at night (local time)
MIN_NOTICE = timedelta(hours=2)  # a reminder shortly before the appointment does not help


@dataclass
class ReminderRun:
    due: int = 0
    sent: int = 0
    failed: int = 0


def _local_midnight(day) -> datetime:
    return timezone.make_aware(datetime.combine(day, time()))


def _reminder_from(appointment: Appointment, days: int) -> datetime:
    """08:00 local time, ``days`` days before the appointment's local date."""
    day = timezone.localdate(appointment.start) - timedelta(days=days)
    return timezone.make_aware(datetime.combine(day, QUIET_BEFORE))


def gets_reminder_email(patient, message_settings: MessageSettings) -> bool:
    return bool(
        message_settings.reminder_emails
        and patient.reminders_enabled
        and patient.reminders_consent_at
        and recipient(patient)
    )


def due_reminders(now: datetime) -> list[Appointment]:
    days = ScheduleSettings.load().reminder_days_before
    if not MessageSettings.load().reminder_emails:
        return []
    if days == 0 or not QUIET_BEFORE <= timezone.localtime(now).time() < QUIET_FROM:
        return []
    last_day = timezone.localdate(now) + timedelta(days=days)
    candidates = (
        Appointment.objects.filter(
            status=Appointment.Status.CONFIRMED,
            reminder_sent_at__isnull=True,
            start__gt=now + MIN_NOTICE,
            start__lt=_local_midnight(last_day + timedelta(days=1)),
            patient__reminders_enabled=True,
            patient__reminders_consent_at__isnull=False,
        )
        .filter(
            Q(patient__user__email_verified_at__isnull=False) | Q(patient__user__isnull=True) & ~Q(patient__email="")
        )
        .select_related("patient__user")
    )
    # Booked or confirmed after the reminder moment: the confirmation e-mail is reminder enough.
    return [a for a in candidates if a.updated_at < _reminder_from(a, days) and recipient(a.patient)]


def send_due_reminders(now: datetime | None = None, *, dry_run: bool = False) -> ReminderRun:
    now = now or timezone.now()
    due = due_reminders(now)
    run = ReminderRun(due=len(due))
    if dry_run:
        return run
    for candidate in due:
        # One transaction per e-mail: a row lock keeps parallel runs from sending twice and a
        # failed e-mail leaves ``reminder_sent_at`` empty, so the next run tries again.
        try:
            with transaction.atomic():
                appointment = (
                    Appointment.objects.select_for_update(skip_locked=True, of=("self",))
                    .filter(pk=candidate.pk, reminder_sent_at__isnull=True, status=Appointment.Status.CONFIRMED)
                    .first()
                )
                if appointment is None:
                    continue
                appointment.reminder_sent_at = now
                appointment.save(update_fields=["reminder_sent_at"])
                start_day = timezone.localdate(appointment.start)
                send_now(
                    candidate.patient,
                    "appointment_reminder",
                    appointment=appointment,
                    start=appointment.start,
                    cancel_until=start_day - timedelta(days=1),
                    can_cancel_online=timezone.localdate(now) < start_day,
                )
        except Exception as error:
            run.failed += 1
            log_failure("appointment_reminder", candidate, error)
        else:
            run.sent += 1
    return run
