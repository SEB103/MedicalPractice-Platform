"""Week calendar in the practice admin. All people are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import local_dt
from appointments.calendar import build_week, week_start
from patients import services as patients
from practice.models import Closure, ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db
CALENDAR = reverse("appointments_calendar")
DST_MONDAY = date(2027, 3, 29)  # first Monday after the switch to summer time


@pytest.fixture
def reception():
    user = get_user_model().objects.create_user("empfang@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=EMPFANG))
    return user


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    rules = ScheduleSettings.load()
    rules.horizon_days = 365 * 3
    rules.save()
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def monday():
    today = timezone.localdate()
    return today - timedelta(days=today.weekday()) + timedelta(days=14)


def patient(last_name="Mustermann", email="max@example.invalid"):
    registered = patients.register_from_website(
        email=email,
        password="Demo-Passwort-2026!",
        first_name="Max",
        last_name=last_name,
        birth_date=date(1980, 5, 17),
    )
    return patients.approve(registered, by=None)


def blocks(week, day_index):
    return [(b.kind, timezone.localtime(b.start).strftime("%H:%M"), b.label) for b in week.days[day_index].blocks]


def test_week_shows_confirmed_requested_blocked_and_free(client, reception, service, monday):
    max_ = patient()
    confirmed = booking.book_by_staff(max_, service, local_dt(monday, time(9)), by=reception)
    booking.request_appointment(patient("Probe", "lena@example.invalid"), service, local_dt(monday, time(10)))
    booking.block_time(local_dt(monday, time(11)), local_dt(monday, time(11, 30)), by=reception)

    week = build_week(monday, can_add=True)
    kinds = blocks(week, 0)
    assert ("confirmed", "09:00", "Mustermann, Max") in kinds
    assert ("requested", "10:00", "Anfrage · Probe, Max") in kinds
    assert ("blocked", "11:00", "Zeit blockiert") in kinds
    assert ("free", "11:30", "frei") in kinds  # 11:30–12:00 fits a 30-minute service
    assert [d.date.weekday() for d in week.days] == [0, 1, 2, 3, 4]

    client.force_login(reception)
    html = client.get(CALENDAR, {"week": monday.isoformat()}).content.decode()
    assert reverse("appointments:inspect", args=[confirmed.pk]) in html
    assert f"start={monday.isoformat()}T11%3A30" in html
    assert "Mustermann, Max" in html and "Beratung" in html


def test_dst_week_positions_by_local_time(reception, service):
    booking.book_by_staff(patient(), service, local_dt(DST_MONDAY, time(9)), by=reception)
    week = build_week(DST_MONDAY, can_add=False)
    [block] = week.days[0].blocks
    assert week.first_hour == 8
    assert (block.top, block.height) == (60, 30)  # 09:00 local is one hour below the 08:00 line


def test_closure_and_short_gaps_are_not_offered(reception, service, monday):
    Closure.objects.create(
        start_date=monday + timedelta(days=2), end_date=monday + timedelta(days=2), reason="Fortbildung"
    )
    booking.block_time(local_dt(monday, time(9, 15)), local_dt(monday, time(12)), by=reception)
    week = build_week(monday, can_add=True)
    assert [k for k, *_ in blocks(week, 0)] == ["blocked"]  # 09:00–09:15 is shorter than 30 minutes
    wednesday = week.days[2]
    assert wednesday.closed == "Geschlossen · Fortbildung" and wednesday.blocks == []


def test_cancelled_hidden_and_weekend_only_with_content(reception, service, monday):
    appointment = booking.book_by_staff(patient(), service, local_dt(monday, time(9)), by=reception)
    booking.cancel_by_practice(appointment, by=reception)
    week = build_week(monday, can_add=False)
    assert blocks(week, 0) == [] and len(week.days) == 5

    saturday = monday + timedelta(days=5)
    booking.block_time(local_dt(saturday, time(7, 30)), local_dt(saturday, time(8)), by=reception)
    week = build_week(monday, can_add=False)
    assert [d.date for d in week.days][-1] == saturday
    assert week.first_hour == 7  # the grid grows for bookings outside the usual hours


def test_week_parameter_and_permission(client, reception, service):
    today = date(2026, 12, 23)
    assert week_start("2026-12-25", today) == date(2026, 12, 21)
    assert week_start("kaputt", today) == date(2026, 12, 21)
    assert week_start(None, today) == date(2026, 12, 21)

    client.force_login(reception)
    assert client.get(CALENDAR, {"week": "kaputt"}).status_code == 200

    editor = get_user_model().objects.create_user("redaktion@example.invalid", "Demo-Passwort-2026!")
    editor.user_permissions.add(Permission.objects.get(codename="access_admin"))
    client.force_login(editor)
    assert client.get(CALENDAR).status_code in (302, 403)


def test_free_slot_link_prefills_booking_form(client, reception, service, monday):
    client.force_login(reception)
    html = client.get(reverse("appointments:add"), {"start": f"{monday.isoformat()}T10:30"}).content.decode()
    assert f"{monday:%Y-%m-%d} 10:30" in html
