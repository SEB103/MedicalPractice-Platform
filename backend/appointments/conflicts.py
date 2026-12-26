"""Appointments that are already booked in time a new rule takes out of the booking.

Rules (recurring blocks, public holidays) never change booked appointments; the practice decides.
"""

from datetime import timedelta

from django.utils import timezone

from practice.models import RecurringBlock

from .availability import ScheduleData, local_dt
from .models import Appointment


def _upcoming():
    booked = (Appointment.Status.REQUESTED, Appointment.Status.CONFIRMED)
    return Appointment.objects.filter(status__in=booked, start__gt=timezone.now()).order_by("start")


def booked_in_block(block: RecurringBlock) -> list[Appointment]:
    def inside(appointment: Appointment) -> bool:
        day = timezone.localdate(appointment.start)
        return (
            block.applies_on(day)
            and appointment.start < local_dt(day, block.end)
            and appointment.end > local_dt(day, block.start)
        )

    return [appointment for appointment in _upcoming() if inside(appointment)]


def booked_on_holidays() -> list[Appointment]:
    appointments = list(_upcoming())
    if not appointments:
        return []
    first, last = (timezone.localdate(a.start) for a in (appointments[0], appointments[-1]))
    schedule = ScheduleData.load(first, last + timedelta(days=1))
    return [a for a in appointments if schedule.holiday_closing(timezone.localdate(a.start))]
