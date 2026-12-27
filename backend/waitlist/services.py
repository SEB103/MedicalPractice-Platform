"""Waiting list: tell patients by e-mail when a time becomes free in the period they want.

A free time is never reserved: whoever requests it first gets it, the usual way. So that ten people
do not run for one time, only as many hear about it as can be seen; the next ones follow after
``HEAD_START`` if there is still something free.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from django.db import transaction
from django.utils import timezone

from appointments.availability import availability
from notifications import calls
from notifications.models import MessageSettings
from notifications.reminders import QUIET_BEFORE, QUIET_FROM
from notifications.services import log_failure, recipient, send_now
from patients.models import Patient
from practice.models import ScheduleSettings, Service

from .models import WaitlistEntry

MAX_ENTRIES = 3
MAX_DAYS_AHEAD = 365
HEAD_START = timedelta(hours=4)
KEEP_AFTER_END = timedelta(days=30)


class TooManyEntries(Exception):
    pass


@dataclass
class WaitlistRun:
    sent: int = 0
    failed: int = 0


def current_entries(patient: Patient):
    """Entries whose period still has bookable days (tomorrow at the earliest)."""
    return patient.waitlist.filter(date_to__gt=timezone.localdate()).select_related("service")


def free_starts(service: Service, date_from: date, date_to: date, now: datetime) -> list[datetime]:
    days = availability(service, date_from, date_to, today=timezone.localdate(now))
    return [start for day in days for start in day["slots"]]


@transaction.atomic
def join(
    patient: Patient, service: Service, date_from: date, date_to: date, *, now: datetime | None = None
) -> WaitlistEntry:
    Patient.objects.select_for_update(of=("self",)).get(pk=patient.pk)  # two requests at once stay within the limit
    if current_entries(patient).count() >= MAX_ENTRIES:
        raise TooManyEntries
    return WaitlistEntry.objects.create(
        patient=patient,
        service=service,
        date_from=date_from,
        date_to=date_to,
        known_starts=free_starts(service, date_from, date_to, now or timezone.now()),
    )


def wait_further(entry: WaitlistEntry, *, now: datetime | None = None) -> WaitlistEntry:
    """The free time did not suit: wait for another one. The next person hears about this one."""
    entry.known_starts = free_starts(entry.service, entry.date_from, entry.date_to, now or timezone.now())
    entry.notified_at = None
    entry.save(update_fields=["known_starts", "notified_at"])
    return entry


def _places(starts: list[datetime], service: Service, buffer: timedelta) -> int:
    """How many people can be seen at ``starts``; overlapping start times count as one place."""
    places, next_free = 0, None
    for start in sorted(starts):
        if next_free is None or start >= next_free:
            places += 1
            next_free = start + timedelta(minutes=service.duration_minutes) + buffer
    return places


def _waiting(today: date) -> dict[Service, list[WaitlistEntry]]:
    entries = WaitlistEntry.objects.filter(
        notified_at__isnull=True,
        date_to__gt=today,
        service__is_active=True,
        patient__status=Patient.Status.APPROVED,
        patient__user__is_active=True,
        patient__user__email_verified_at__isnull=False,
    ).select_related("patient__user", "service")
    by_service = defaultdict(list)
    for entry in entries:
        by_service[entry.service].append(entry)
    return by_service


def notify_waiting(now: datetime | None = None) -> WaitlistRun:
    """Tell the people who have waited longest about free times; meant to run every 15 minutes."""
    now = now or timezone.now()
    run = WaitlistRun()
    if not QUIET_BEFORE <= timezone.localtime(now).time() < QUIET_FROM:
        return run
    buffer = timedelta(minutes=ScheduleSettings.load().buffer_minutes)
    for service, entries in _waiting(timezone.localdate(now)).items():
        free = free_starts(service, min(e.date_from for e in entries), max(e.date_to for e in entries), now)
        if not free:
            continue
        for entry in entries:
            known = set(entry.known_starts)
            starts = [
                start
                for start in free
                if start not in known and entry.date_from <= timezone.localdate(start) <= entry.date_to
            ]
            if not starts:
                continue
            # People told in the last hours may still be deciding about the same times.
            deciding = WaitlistEntry.objects.filter(
                service=service,
                notified_at__gt=now - HEAD_START,
                date_from__lte=entry.date_to,
                date_to__gte=entry.date_from,
            ).count()
            if deciding < _places(starts, service, buffer):
                _notify(entry, starts[0], now, run)
    return run


def _notify(candidate: WaitlistEntry, start: datetime, now: datetime, run: WaitlistRun) -> None:
    # One transaction per e-mail: the row lock keeps parallel runs from sending twice, and a failed
    # e-mail leaves ``notified_at`` empty, so the next run tries again.
    try:
        with transaction.atomic():
            entry = (
                WaitlistEntry.objects.select_for_update(skip_locked=True, of=("self",))
                .filter(pk=candidate.pk, notified_at__isnull=True)
                .first()
            )
            if entry is None or not recipient(candidate.patient):
                return
            entry.notified_at = now
            entry.save(update_fields=["notified_at"])
            if MessageSettings.load().waitlist_emails:
                send_now(candidate.patient, "waitlist_slot", start=start)
            else:
                calls.add(candidate.patient, "waitlist_slot", start=start)
    except Exception as error:
        run.failed += 1
        log_failure("waitlist_slot", candidate, error)
    else:
        run.sent += 1


def purge_ended(today: date | None = None) -> int:
    """Delete entries 30 days after the end of their period."""
    today = today or timezone.localdate()
    return WaitlistEntry.objects.filter(date_to__lt=today - KEEP_AFTER_END).delete()[0]
