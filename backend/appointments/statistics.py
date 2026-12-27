"""Statistics for the practice: how many appointments took place, were cancelled and so on.

Only totals, never names. An appointment counts once, in the month it was planned for:
the old times of a moved appointment (``moved``) and an open or failed request to move one that
is counted itself are left out. Deleted appointments (retention, erased patients) are missing.
"""

import csv
import io
from dataclasses import dataclass, fields
from datetime import date, datetime, time

from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .availability import local_dt
from .models import Appointment

S = Appointment.Status
DEFAULT_MONTHS = 12


@dataclass(frozen=True)
class Counts:
    attended: int = 0
    no_show: int = 0
    cancelled: int = 0
    declined: int = 0
    unanswered: int = 0
    upcoming: int = 0
    online: int = 0
    practice: int = 0

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(*(getattr(self, f.name) + getattr(other, f.name) for f in fields(self)))

    @property
    def total(self) -> int:
        return self.online + self.practice

    @property
    def values(self) -> list[int]:
        """In the order of ``COLUMNS``."""
        return [getattr(self, name) for name, _label in COLUMNS]


COLUMNS = [
    ("attended", _("Attended")),
    ("no_show", _("No-show")),
    ("cancelled", _("Cancelled")),
    ("declined", _("Declined")),
    ("unanswered", _("Not answered")),
    ("upcoming", _("Still ahead")),
    ("total", _("Total")),
    ("online", _("Booked online")),
    ("practice", _("Entered by the practice")),
]


@dataclass(frozen=True)
class Row:
    month: date | None
    service: str
    counts: Counts


@dataclass(frozen=True)
class Report:
    months: list[Row]
    services: list[Row]
    details: list[Row]
    total: Counts


def next_month(month: date) -> date:
    return date(month.year + month.month // 12, month.month % 12 + 1, 1)


def months_between(first: date, last: date) -> list[date]:
    months = [first]
    while months[-1] < last:
        months.append(next_month(months[-1]))
    return months


def first_month(today: date) -> date:
    """The earliest month to choose: the first appointment, at least the default period."""
    index = today.year * 12 + today.month - DEFAULT_MONTHS
    default = date(index // 12, index % 12 + 1, 1)
    earliest = Appointment.objects.filter(patient__isnull=False).order_by("start").values_list("start", flat=True)[:1]
    if not earliest:
        return default
    return min(default, timezone.localdate(earliest[0], timezone.get_default_timezone()).replace(day=1))


def read_period(start: str | None, end: str | None, choices: list[date]) -> tuple[date, date]:
    """First and last month from ``YYYY-MM`` texts; the last twelve months where they are unusable."""
    known = {f"{month:%Y-%m}": month for month in choices}
    first, last = known.get(start or "", choices[-DEFAULT_MONTHS]), known.get(end or "", choices[-1])
    return min(first, last), max(first, last)


def statistics(first: date, last: date, *, now: datetime | None = None) -> Report:
    """Counts for the months ``first`` to ``last`` (both the first day of a month, both included)."""
    now = now or timezone.now()
    past, ahead = Q(end__lte=now), Q(end__gt=now)
    rows = (
        Appointment.objects.filter(
            patient__isnull=False,
            moved=False,
            start__gte=local_dt(first, time(0)),
            start__lt=local_dt(next_month(last), time(0)),
        )
        # A request to move an appointment that still counts itself.
        .exclude(replaces__moved=False, status__in=(S.REQUESTED, S.DECLINED, S.CANCELLED))
        .order_by()
        .annotate(month=TruncMonth("start", tzinfo=timezone.get_default_timezone()))
        .values("month", "service_id", "service__title", "service__sort_order")
        .annotate(
            attended=Count("pk", filter=Q(status=S.CONFIRMED) & past),
            no_show=Count("pk", filter=Q(status=S.NO_SHOW)),
            cancelled=Count("pk", filter=Q(status=S.CANCELLED)),
            declined=Count("pk", filter=Q(status=S.DECLINED)),
            unanswered=Count("pk", filter=Q(status=S.REQUESTED, start__lte=now)),
            upcoming=Count("pk", filter=Q(status=S.CONFIRMED) & ahead | Q(status=S.REQUESTED, start__gt=now)),
            online=Count("pk", filter=Q(booked_online=True)),
            practice=Count("pk", filter=Q(booked_online=False)),
        )
        .order_by("month", "service__sort_order", "service_id")
    )
    details = []
    by_month = dict.fromkeys(months_between(first, last), Counts())
    by_service: dict[tuple, Row] = {}
    total = Counts()
    for row in rows:
        month = timezone.localdate(row["month"], timezone.get_default_timezone())
        title = row["service__title"] or "—"
        counts = Counts(*(row[f.name] for f in fields(Counts)))
        details.append(Row(month, title, counts))
        by_month[month] += counts
        key = (row["service__sort_order"] or 0, row["service_id"] or 0)
        before = by_service[key].counts if key in by_service else Counts()
        by_service[key] = Row(None, title, before + counts)
        total += counts
    return Report(
        months=[Row(month, "", counts) for month, counts in by_month.items()],
        services=[by_service[key] for key in sorted(by_service)],
        details=details,
        total=total,
    )


def csv_text(report: Report) -> str:
    """One line per month and appointment type; semicolons and a byte order mark for Excel."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
    writer.writerow([_("Month"), _("Appointment type"), *(label for _name, label in COLUMNS)])
    for row in report.details:
        # Excel would run a title that starts like a formula.
        title = f"'{row.service}" if row.service[0] in "=+-@\t\r" else row.service
        writer.writerow([f"{row.month:%Y-%m}", title, *row.counts.values])
    return "\ufeff" + output.getvalue()
