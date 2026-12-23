"""Automatic deletion of old appointments after the period the practice chose (Terminregeln).

Nothing is deleted while ``appointment_retention_months`` is empty. Patient records stay; only
appointments that *ended* more than N months ago go, whatever their status.
"""

import calendar
from datetime import datetime

from django.db import transaction
from django.utils import timezone
from wagtail.log_actions import log

from practice.models import ScheduleSettings

from .models import Appointment


def months_before(moment: datetime, months: int) -> datetime:
    """Same local wall-clock time ``months`` calendar months earlier (day clamped to month end)."""
    local = timezone.localtime(moment)
    index = local.year * 12 + (local.month - 1) - months
    year, month = divmod(index, 12)
    day = min(local.day, calendar.monthrange(year, month + 1)[1])
    return local.replace(year=year, month=month + 1, day=day)


@transaction.atomic
def purge_old_appointments(*, now: datetime | None = None, dry_run: bool = False) -> int | None:
    """Delete expired appointments; returns their number, or ``None`` when no period is set."""
    settings = ScheduleSettings.load()
    months = settings.appointment_retention_months
    if not months:
        return None
    cutoff = months_before(now or timezone.now(), months)
    old = Appointment.objects.filter(end__lt=cutoff)
    count = old.count()
    if dry_run or count == 0:
        return count
    old.delete()
    log(
        instance=settings,
        action="appointments.purged",
        title="Terminregeln",
        data={"count": count, "months": months},
    )
    return count
