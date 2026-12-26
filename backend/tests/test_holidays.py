"""Public holidays of the federal state: dates, consultation hours, website and admin. All data is fictional."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone, translation

from accounts.roles import PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import ScheduleData, availability, local_dt, staff_slots
from appointments.calendar import build_week
from patients import services as patients
from practice.holidays import FederalState, holidays
from practice.models import Closure, ScheduleSettings, Service, SpecialHours, WeeklyWindow

EPIPHANY = date(2027, 1, 6)  # a Wednesday, holiday in Baden-Württemberg
NOW = datetime(2026, 12, 20, 9, tzinfo=UTC)


def names(year, state):
    with translation.override("de"):
        return {day: str(name) for day, name in holidays(year, state).items()}


def test_baden_wuerttemberg_2027():
    assert names(2027, "BW") == {
        date(2027, 1, 1): "Neujahr",
        date(2027, 1, 6): "Heilige Drei Könige",
        date(2027, 3, 26): "Karfreitag",
        date(2027, 3, 29): "Ostermontag",
        date(2027, 5, 1): "Tag der Arbeit",
        date(2027, 5, 6): "Christi Himmelfahrt",
        date(2027, 5, 17): "Pfingstmontag",
        date(2027, 5, 27): "Fronleichnam",
        date(2027, 10, 3): "Tag der Deutschen Einheit",
        date(2027, 11, 1): "Allerheiligen",
        date(2027, 12, 25): "1. Weihnachtstag",
        date(2027, 12, 26): "2. Weihnachtstag",
    }


@pytest.mark.parametrize(
    "name, year, day, states",
    [
        ("Frauentag", 2027, date(2027, 3, 8), {"BE", "MV"}),
        ("Fronleichnam", 2027, date(2027, 5, 27), {"BW", "BY", "HE", "NW", "RP", "SL"}),
        ("Mariä Himmelfahrt", 2027, date(2027, 8, 15), {"SL"}),
        ("Weltkindertag", 2027, date(2027, 9, 20), {"TH"}),
        ("Reformationstag", 2027, date(2027, 10, 31), {"BB", "HB", "HH", "MV", "NI", "SN", "ST", "SH", "TH"}),
        ("Allerheiligen", 2027, date(2027, 11, 1), {"BW", "BY", "NW", "RP", "SL"}),
        ("Buß- und Bettag", 2027, date(2027, 11, 17), {"SN"}),
        ("Buß- und Bettag", 2028, date(2028, 11, 22), {"SN"}),
        ("Ostersonntag", 2027, date(2027, 3, 28), {"BB"}),
        ("75. Jahrestag des Volksaufstands", 2028, date(2028, 6, 17), {"BE"}),
    ],
)
def test_regional_holidays(name, year, day, states):
    assert {state for state in FederalState.values if names(year, state).get(day) == name} == states


def test_no_state_means_no_holidays():
    assert holidays(2027, "") == {}


@pytest.fixture
def rules(db):
    rules = ScheduleSettings.load()
    rules.federal_state = "BW"
    rules.horizon_days = 365 * 3
    rules.save()
    return rules


@pytest.fixture
def service(rules):
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(10))
    return Service.objects.create(title="Beratung", duration_minutes=30)


def starts(service, day):
    return [timezone.localtime(s).strftime("%H:%M") for s in staff_slots(service, day, now=NOW)]


def test_holiday_has_no_free_times(service):
    assert starts(service, EPIPHANY) == []
    assert starts(service, EPIPHANY + timedelta(days=1)) == ["09:00", "09:15", "09:30"]


def test_no_state_keeps_old_behaviour(service, rules):
    rules.federal_state = ""
    rules.save()
    assert starts(service, EPIPHANY) == ["09:00", "09:15", "09:30"]


def test_special_hours_open_a_holiday(service):
    SpecialHours.objects.create(date=EPIPHANY, start=time(14), end=time(15))
    assert starts(service, EPIPHANY) == ["14:00", "14:15", "14:30"]
    Closure.objects.create(start_date=EPIPHANY, end_date=EPIPHANY)
    assert starts(service, EPIPHANY) == []


def next_holiday() -> date:
    """The next holiday after today that falls on a working day."""
    today = timezone.localdate()
    days = sorted({**holidays(today.year, "BW"), **holidays(today.year + 1, "BW")})
    return next(day for day in days if day > today and day.weekday() < 5)


def test_patients_are_not_offered_a_holiday(service):
    day = next_holiday()
    offered = [d["date"] for d in availability(service, day, day + timedelta(days=14))]
    assert offered and day not in offered


def test_website_lists_the_holiday_as_closed_day(client, service):
    day = next_holiday()

    def listed(**headers):
        closures = client.get("/api/v1/practice/schedule/", headers=headers).json()["closures"]
        assert closures == sorted(closures, key=lambda c: c["start_date"])
        return {c["start_date"]: c["reason"] for c in closures if c["start_date"] == c["end_date"]}

    assert listed()[str(day)] == names(day.year, "BW")[day]
    with translation.override("en"):
        assert listed(**{"X-Language": "en"})[str(day)] == str(holidays(day.year, "BW")[day])
    # Weekends without consultation hours and days with special hours are not worth a notice.
    assert all(date.fromisoformat(d).weekday() < 5 for d in listed())
    SpecialHours.objects.create(date=day, start=time(9), end=time(10))
    assert str(day) not in listed()


def test_admin_calendar_names_the_holiday(service):
    with translation.override("de"):
        monday = EPIPHANY - timedelta(days=2)
        wednesday = build_week(monday, can_add=True, now=NOW).days[2]
        assert wednesday.closed == "Geschlossen · Heilige Drei Könige"
        assert wednesday.blocks == []
        SpecialHours.objects.create(date=EPIPHANY, start=time(14), end=time(15))
        wednesday = build_week(monday, can_add=True, now=NOW).days[2]
        assert wednesday.closed is None
        assert str(wednesday.holiday) == "Heilige Drei Könige"
        assert [b.kind for b in wednesday.blocks] == ["free"]


def test_period_over_new_year(rules):
    data = ScheduleData.load(date(2026, 12, 20), date(2027, 1, 10))
    assert set(data.holidays) == {date(2026, 12, 25), date(2026, 12, 26), date(2027, 1, 1), EPIPHANY}


def test_saving_the_state_names_booked_appointments(client, service, rules):
    """Booked appointments stay; the practice is told which ones fall on a holiday."""
    rules.federal_state = ""
    rules.save()
    day = next_holiday()
    patient = patients.create_by_staff(by=None, first_name="Max", last_name="Mustermann", birth_date="1980-05-17")
    appointment = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    booking.book_by_staff(patient, service, local_dt(day + timedelta(days=60), time(9)), by=None)
    lead = get_user_model().objects.create_user("lead@example.invalid", "Demo-Passwort-2026!")
    lead.groups.add(Group.objects.get(name=PRAXISLEITUNG))
    client.force_login(lead)
    url = reverse("wagtailsettings:edit", args=["practice", "schedulesettings", rules.pk])
    form = {
        "federal_state": "BW",
        "slot_step_minutes": 15,
        "buffer_minutes": 10,
        "horizon_days": 90,
        "max_open_requests": 3,
        "reminder_days_before": 1,
        "appointment_retention_months": "",
    }
    html = client.post(url, form, follow=True).content.decode()
    assert f"{day:%d.%m.%Y} 09:00" in html and "bleiben bestehen" in html
    assert "Mustermann" not in html
    appointment.refresh_from_db()
    assert appointment.status == "confirmed"
    html = client.post(url, form | {"federal_state": ""}, follow=True).content.decode()
    assert "bleiben bestehen" not in html
