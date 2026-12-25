"""Free-slot calculation over all practice appointments (Europe/Berlin wall time)."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django.utils import timezone

from practice.models import Closure, ScheduleSettings, Service, SpecialHours, WeeklyWindow

from .models import ACTIVE_STATUSES, Appointment

Window = tuple[time, time]
Span = tuple[datetime, datetime]


def local_dt(day: date, at: time) -> datetime:
    return datetime.combine(day, at, tzinfo=timezone.get_default_timezone())


@dataclass(frozen=True)
class ScheduleData:
    """Everything that decides about free time between two days, loaded once.

    The number of queries does not depend on the length of the period.
    """

    rules: ScheduleSettings
    weekly: dict[int, list[Window]]
    special: dict[date, list[Window]]
    closures: list[tuple[date, date]]
    occupied: list[Span]

    @classmethod
    def load(cls, date_from: date, date_to: date, *, exclude: Appointment | None = None) -> "ScheduleData":
        weekly, special = defaultdict(list), defaultdict(list)
        for weekday, start, end in WeeklyWindow.objects.values_list("weekday", "start", "end"):
            weekly[weekday].append((start, end))
        for day, start, end in SpecialHours.objects.filter(date__range=(date_from, date_to)).values_list(
            "date", "start", "end"
        ):
            special[day].append((start, end))
        occupied = Appointment.objects.filter(
            status__in=ACTIVE_STATUSES,
            start__lt=local_dt(date_to + timedelta(days=1), time.min),
            occupied_until__gt=local_dt(date_from, time.min),
        )
        if exclude is not None:
            occupied = occupied.exclude(pk=exclude.pk)
        return cls(
            rules=ScheduleSettings.load(),
            weekly=dict(weekly),
            special=dict(special),
            closures=list(
                Closure.objects.filter(start_date__lte=date_to, end_date__gte=date_from).values_list(
                    "start_date", "end_date"
                )
            ),
            occupied=list(occupied.values_list("start", "occupied_until")),
        )

    def windows(self, day: date) -> list[Window]:
        """Consultation hours: a closure beats special hours, special hours beat weekly hours."""
        if any(start <= day <= end for start, end in self.closures):
            return []
        return self.special.get(day) or self.weekly.get(day.weekday(), [])

    def busy(self, day: date) -> list[Span]:
        day_start, day_end = local_dt(day, time.min), local_dt(day + timedelta(days=1), time.min)
        return [(start, end) for start, end in self.occupied if start < day_end and end > day_start]


def is_bookable_day(day: date, today: date, rules: ScheduleSettings) -> bool:
    return today < day <= today + timedelta(days=rules.horizon_days)


def available_slots(
    service: Service,
    day: date,
    *,
    today: date | None = None,
    exclude: Appointment | None = None,
    data: ScheduleData | None = None,
) -> list[datetime]:
    """Start times on ``day`` where ``service`` plus the pause fits without overlapping.

    ``data`` avoids loading the schedule again for every day; it must cover ``day`` (``exclude`` is
    then given to ``ScheduleData.load``).
    """
    data = data or ScheduleData.load(day, day, exclude=exclude)
    rules = data.rules
    if not is_bookable_day(day, today or timezone.localdate(), rules):
        return []
    duration = timedelta(minutes=service.duration_minutes)
    occupied = duration + timedelta(minutes=rules.buffer_minutes)
    step = timedelta(minutes=rules.slot_step_minutes)
    busy_spans = data.busy(day)

    slots = []
    for window_start, window_end in data.windows(day):
        start, limit = local_dt(day, window_start), local_dt(day, window_end)
        while start + duration <= limit:
            if not any(start < b_end and start + occupied > b_start for b_start, b_end in busy_spans):
                slots.append(start)
            start += step
    return slots


def availability(service: Service, date_from: date, date_to: date) -> list[dict]:
    """Days with free slots; the period is cut to the bookable days (tomorrow … horizon)."""
    today = timezone.localdate()
    horizon = today + timedelta(days=ScheduleSettings.load().horizon_days)
    first, last = max(date_from, today + timedelta(days=1)), min(date_to, horizon)
    if first > last:
        return []
    data = ScheduleData.load(first, last)
    days = []
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        slots = available_slots(service, day, today=today, data=data)
        if slots:
            days.append({"date": day, "slots": slots})
    return days
