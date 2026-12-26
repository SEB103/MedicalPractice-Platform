"""Recurring blocks: weekly or every two weeks, only for the free times. All data is fictional."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone, translation

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import availability, local_dt, staff_slots
from appointments.calendar import build_week
from patients import services as patients
from practice.models import RecurringBlock, ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db
MONDAY = date(2027, 3, 22)  # the clocks change on Sunday, 28 March 2027
NOW = datetime(2027, 3, 1, 9, tzinfo=UTC)
WEEK = timedelta(days=7)


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    rules = ScheduleSettings.load()
    rules.buffer_minutes = 0
    rules.slot_step_minutes = 30
    rules.horizon_days = 365 * 3
    rules.save()
    return Service.objects.create(title="Beratung", duration_minutes=30)


def block(**values):
    defaults = {"weekday": 0, "start": time(10), "end": time(12), "valid_from": MONDAY, "note": "Teambesprechung"}
    return RecurringBlock.objects.create(**defaults | values)


def starts(service, day):
    return [timezone.localtime(s).strftime("%H:%M") for s in staff_slots(service, day, now=NOW)]


def staff(role, email):
    user = get_user_model().objects.create_user(email, "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=role))
    return user


ALL = ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30"]


def test_block_removes_free_times_on_its_weekday(service):
    block()
    assert starts(service, MONDAY) == ["09:00", "09:30"]
    assert starts(service, MONDAY + timedelta(days=1)) == ALL
    assert starts(service, MONDAY - WEEK) == ALL


def test_block_across_dst_change(service):
    """The block keeps its clock time before and after the change to summer time."""
    block()
    assert starts(service, MONDAY) == starts(service, MONDAY + WEEK) == ["09:00", "09:30"]


def test_block_ends_with_valid_until(service):
    block(valid_until=MONDAY + WEEK)
    assert starts(service, MONDAY + WEEK) == ["09:00", "09:30"]
    assert starts(service, MONDAY + 2 * WEEK) == ALL


@pytest.mark.parametrize("valid_from", [MONDAY, MONDAY - timedelta(days=4)])  # Thursday before: same first Monday
def test_biweekly_block_counts_from_valid_from(service, valid_from):
    block(every_weeks=2, valid_from=valid_from)
    assert [len(starts(service, MONDAY + n * WEEK)) for n in range(5)] == [2, 6, 2, 6, 2]


def test_patients_are_not_offered_blocked_time(service):
    tomorrow = timezone.localdate() + timedelta(days=1)
    for weekday in range(5):
        block(weekday=weekday, valid_from=tomorrow)
    days = availability(service, tomorrow, tomorrow + WEEK)
    assert days and all(len(day["slots"]) == 2 for day in days)


def test_staff_can_still_book_in_a_block(service):
    block()
    patient = patients.create_by_staff(by=None, first_name="Max", last_name="Mustermann", birth_date="1980-05-17")
    assert booking.book_by_staff(patient, service, local_dt(MONDAY, time(10)), by=None).status == "confirmed"


def test_block_note_not_public(client, service):
    block(valid_from=timezone.localdate())
    for url in ("/api/v1/practice/schedule/", f"{reverse('api-availability')}?service={service.pk}"):
        response = client.get(url)
        assert response.status_code == 200
        assert "Teambesprechung" not in response.content.decode()


def test_admin_calendar_shows_the_block(service):
    saved = block()
    with translation.override("de"):
        day = build_week(MONDAY, can_add=True, can_edit_blocks=True, now=NOW).days[0]
        shown = [(b.kind, timezone.localtime(b.start).strftime("%H:%M"), str(b.label), b.detail) for b in day.blocks]
        assert shown == [("blocked", "10:00", "Zeit blockiert", "Teambesprechung"), ("free", "09:00", "frei", "")]
        assert day.blocks[0].url == reverse("recurringblock:edit", args=[saved.pk])
        assert build_week(MONDAY, can_add=True, now=NOW).days[0].blocks[0].url is None


def test_wrong_times_and_dates_are_rejected():
    with pytest.raises(ValidationError):
        RecurringBlock(weekday=0, start=time(12), end=time(10), valid_from=MONDAY).full_clean()
    with pytest.raises(ValidationError):
        RecurringBlock(
            weekday=0, start=time(9), end=time(10), valid_from=MONDAY, valid_until=MONDAY - WEEK
        ).full_clean()


def test_saving_a_block_names_booked_appointments(client, service):
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday()) + 2 * WEEK
    patient = patients.create_by_staff(by=None, first_name="Max", last_name="Mustermann", birth_date="1980-05-17")
    inside = booking.book_by_staff(patient, service, local_dt(monday, time(9, 45)), by=None)
    booking.book_by_staff(patient, service, local_dt(monday, time(9)), by=None)
    client.force_login(staff(PRAXISLEITUNG, "lead@example.invalid"))
    form = {
        "weekday": 0,
        "start": "10:00",
        "end": "12:00",
        "every_weeks": 1,
        "valid_from": f"{today}",
        "valid_until": "",
        "note": "Teambesprechung",
    }
    html = client.post(reverse("recurringblock:add"), form, follow=True).content.decode()
    assert "Wiederholung" in html and "jede Woche" in html  # the list after saving
    assert f"{monday:%d.%m.%Y} 09:45" in html and "bleiben bestehen" in html
    assert f"{monday:%d.%m.%Y} 09:00" not in html and "Mustermann" not in html
    inside.refresh_from_db()
    assert inside.status == "confirmed"
    saved = RecurringBlock.objects.get()
    html = client.post(
        reverse("recurringblock:edit", args=[saved.pk]), form | {"start": "11:00"}, follow=True
    ).content.decode()
    assert "bleiben bestehen" not in html


@pytest.mark.parametrize("name", ["recurringblock", "weeklywindow", "specialhours", "closure"])
def test_unreadable_values_show_the_form_again(client, name):
    client.force_login(staff(PRAXISLEITUNG, "lead@example.invalid"))
    form = {"weekday": 0, "start": "25:99", "end": "", "date": "x", "start_date": "x", "valid_from": "x"}
    assert client.post(reverse(f"{name}:add"), form).status_code == 200


def test_reception_cannot_change_blocks(client):
    client.force_login(staff(EMPFANG, "empfang@example.invalid"))
    assert client.get(reverse("recurringblock:add")).status_code == 302
