"""Automatic deletion of old appointments after the period chosen in Terminregeln."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from wagtail.models import ModelLogEntry

from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from appointments.retention import months_before, purge_old_appointments
from patients import services as patients
from practice.models import ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db
BERLIN = ZoneInfo("Europe/Berlin")


@pytest.fixture
def setup():
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(8), end=time(18))
    staff = get_user_model().objects.create_superuser("tech@example.invalid", "x-local-only-9")
    service = Service.objects.create(title="Beratung", duration_minutes=30)
    patient = patients.create_by_staff(by=staff, first_name="Max", last_name="Muster", birth_date=date(1980, 1, 1))
    return staff, service, patient


def appointment(setup, days_ago, hour=10, **extra):
    staff, service, patient = setup
    start = local_dt(timezone.localdate() - timedelta(days=days_ago), time(hour))
    return Appointment.objects.create(
        patient=patient,
        service=service,
        start=start,
        end=start + timedelta(minutes=30),
        occupied_until=start + timedelta(minutes=30),
        status=extra.get("status", "confirmed"),
    )


def set_months(months):
    settings = ScheduleSettings.load()
    settings.appointment_retention_months = months
    settings.save()


def test_no_purge_when_unset(setup):
    old = appointment(setup, 2000)
    assert purge_old_appointments() is None
    assert Appointment.objects.filter(pk=old.pk).exists()
    assert "Keine Aufbewahrungsfrist" in _run_command()


def _run_command():
    from io import StringIO

    out = StringIO()
    call_command("purge_old_appointments", stdout=out)
    return out.getvalue()


def test_purges_only_older_than_n_months(setup):
    set_months(12)
    old = appointment(setup, 400, status="cancelled")
    blocked = Appointment.objects.create(
        start=old.start + timedelta(hours=3),
        end=old.start + timedelta(hours=4),
        occupied_until=old.start + timedelta(hours=4),
        status="blocked",
    )
    recent = appointment(setup, 300)
    future = booking.book_by_staff(
        setup[2], setup[1], local_dt(timezone.localdate() + timedelta(days=3), time(9)), by=setup[0]
    )
    assert purge_old_appointments(dry_run=True) == 2
    assert Appointment.objects.count() == 4
    assert purge_old_appointments() == 2
    assert set(Appointment.objects.values_list("pk", flat=True)) == {recent.pk, future.pk}
    assert setup[2].__class__.objects.filter(pk=setup[2].pk).exists()
    assert not Appointment.objects.filter(pk=blocked.pk).exists()


def test_purge_logged_with_count(setup):
    set_months(6)
    appointment(setup, 400)
    appointment(setup, 401)
    purge_old_appointments()
    entry = ModelLogEntry.objects.get(action="appointments.purged")
    assert entry.data == {"count": 2, "months": 6}
    assert purge_old_appointments() == 0
    assert ModelLogEntry.objects.filter(action="appointments.purged").count() == 1


def test_months_before_clamps_day_and_keeps_local_time():
    moment = datetime(2027, 3, 31, 3, 20, tzinfo=BERLIN)
    assert months_before(moment, 1) == datetime(2027, 2, 28, 3, 20, tzinfo=BERLIN)
    assert months_before(moment, 14).date() == date(2026, 1, 31)
