"""Week model for the admin calendar: consultation hours, active appointments and free time.

Positions are minutes from the top of the grid in local time (Europe/Berlin), so DST weeks are drawn
at the clock time staff expect.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Literal

from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode
from django.utils.translation import gettext_lazy as _

from practice.models import Closure, RecurringBlock, Service

from .availability import ScheduleData, local_dt
from .models import ACTIVE_STATUSES, Appointment

DEFAULT_HOURS = (8, 18)
Kind = Literal["confirmed", "requested", "blocked", "free", "window"]


@dataclass
class Block:
    kind: Kind
    start: datetime
    end: datetime
    label: str
    url: str | None
    detail: str = ""
    top: int = 0
    height: int = 0


@dataclass
class Day:
    date: date
    windows: list[Block] = field(default_factory=list)
    blocks: list[Block] = field(default_factory=list)
    closed: str | None = None
    holiday: str | None = None


@dataclass
class Week:
    monday: date
    days: list[Day]
    first_hour: int
    last_hour: int

    @property
    def hours(self) -> list[int]:
        return list(range(self.first_hour, self.last_hour))

    @property
    def height(self) -> int:
        return (self.last_hour - self.first_hour) * 60


def week_start(value: str | None, today: date) -> date:
    """Monday of the week containing ``value`` (ISO date), or of the current week."""
    try:
        day = date.fromisoformat(value) if value else today
    except ValueError:
        day = today
    return day - timedelta(days=day.weekday())


def _minutes(moment: datetime) -> int:
    local = timezone.localtime(moment)
    return local.hour * 60 + local.minute


def _end_minutes(block: "Block") -> int:
    """Minutes of the block end on its own day; an end after midnight is cut at 24:00."""
    if timezone.localdate(block.end) > timezone.localdate(block.start):
        return 24 * 60
    return _minutes(block.end)


def _appointment_block(appointment: Appointment) -> Block:
    if appointment.status == Appointment.Status.BLOCKED:
        kind, label = "blocked", _("Time blocked")
    else:
        patient = appointment.patient
        label = f"{patient.last_name}, {patient.first_name}" if patient else "—"
        kind = "requested" if appointment.status == Appointment.Status.REQUESTED else "confirmed"
        if kind == "requested":
            label = f"{_('Request')} · {label}"
    return Block(
        kind=kind,
        start=appointment.start,
        end=appointment.end,
        label=label,
        detail=str(appointment.service or ""),
        url=reverse("appointments:inspect", args=[appointment.pk]),
    )


def _recurring_block(day: date, block: RecurringBlock, can_edit: bool) -> Block:
    return Block(
        kind="blocked",
        start=local_dt(day, block.start),
        end=local_dt(day, block.end),
        label=_("Time blocked"),
        detail=block.note,
        url=reverse("recurringblock:edit", args=[block.pk]) if can_edit else None,
    )


def _free_blocks(day: date, windows, busy, shortest: timedelta | None, now: datetime) -> list[Block]:
    if shortest is None:
        return []
    add_url = reverse("appointments:add")
    blocks = []
    for window_start, window_end in windows:
        cursor, limit = max(local_dt(day, window_start), now), local_dt(day, window_end)
        cursor = cursor.replace(second=0, microsecond=0)
        if cursor.minute % 5:
            cursor += timedelta(minutes=5 - cursor.minute % 5)
        for span_start, span_end in sorted(busy) + [(limit, limit)]:
            gap_end = min(span_start, limit)
            if gap_end - cursor >= shortest:
                local = timezone.localtime(cursor)
                blocks.append(
                    Block(
                        kind="free",
                        start=cursor,
                        end=gap_end,
                        label=_("free"),
                        url=f"{add_url}?{urlencode({'start': local.strftime('%Y-%m-%dT%H:%M')})}",
                    )
                )
            cursor = max(cursor, span_end)
            if cursor >= limit:
                break
    return blocks


def _closed_label(closure: Closure | None, holiday: str | None) -> str | None:
    if closure is None and holiday is None:
        return None
    note = (closure.internal_note or closure.reason) if closure else holiday
    return f"{_('Closed')} · {note}" if note else str(_("Closed"))


def build_week(monday: date, *, can_add: bool, can_edit_blocks: bool = False, now: datetime | None = None) -> Week:
    now = now or timezone.now()
    week_end = monday + timedelta(days=7)
    appointments = list(
        Appointment.objects.filter(
            status__in=ACTIVE_STATUSES,
            start__lt=local_dt(week_end, time.min),
            end__gt=local_dt(monday, time.min),
        ).select_related("patient", "service")
    )
    durations = Service.objects.filter(is_active=True).values_list("duration_minutes", flat=True)
    shortest = timedelta(minutes=min(durations)) if can_add and durations else None
    schedule = ScheduleData.load(monday, week_end - timedelta(days=1))
    closures = list(Closure.objects.filter(start_date__lt=week_end, end_date__gte=monday))

    days = []
    for offset in range(7):
        day = monday + timedelta(days=offset)
        start, end = local_dt(day, time.min), local_dt(day + timedelta(days=1), time.min)
        todays = [a for a in appointments if start <= a.start < end]
        windows = schedule.windows(day)
        closure = next((c for c in closures if c.start_date <= day <= c.end_date), None)
        if offset >= 5 and not windows and not todays:
            continue
        recurring = schedule.blocks(day) if windows else []
        busy = [(a.start, a.occupied_until) for a in todays]
        busy += [(local_dt(day, block.start), local_dt(day, block.end)) for block in recurring]
        days.append(
            Day(
                date=day,
                windows=[
                    Block("window", local_dt(day, s), local_dt(day, e), _("Consultation time"), None)
                    for s, e in windows
                ],
                # Recurring blocks first: an appointment booked inside one is drawn on top.
                blocks=[_recurring_block(day, block, can_edit_blocks) for block in recurring]
                + [_appointment_block(a) for a in todays]
                + _free_blocks(day, windows, busy, shortest, now),
                closed=_closed_label(closure, schedule.holiday_closing(day)),
                holiday=schedule.holidays.get(day),
            )
        )

    all_blocks = [b for d in days for b in d.windows + d.blocks]
    first = min([DEFAULT_HOURS[0]] + [_minutes(b.start) // 60 for b in all_blocks])
    last = max([DEFAULT_HOURS[1]] + [-(-_end_minutes(b) // 60) for b in all_blocks])
    for block in all_blocks:
        block.top = _minutes(block.start) - first * 60
        block.height = max(_end_minutes(block) - _minutes(block.start), 15)
    return Week(monday=monday, days=days, first_hour=first, last_hour=min(last, 24))
