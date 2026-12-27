"""Statistics report of the practice admin: counts per month and appointment type. People are fictional."""

import csv
import io
from datetime import date, datetime, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from appointments.statistics import statistics
from patients import services as patients
from practice.models import ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db
S = Appointment.Status
NOW = local_dt(date(2026, 6, 15), time(12))


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def patient():
    person = patients.register_from_website(
        email="max@example.invalid",
        password="Demo-Passwort-2026!",
        first_name="Max",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
    )
    return patients.approve(person, by=None)


@pytest.fixture
def day():
    candidate = timezone.localdate() + timedelta(days=3)
    return candidate + timedelta(days=(7 - candidate.weekday()) % 7)


def staff(role):
    user = get_user_model().objects.create_user(f"{role.lower()}@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=role))
    return user


def entry(patient, service, start: datetime, status, **fields):
    end = start + timedelta(minutes=30)
    return Appointment.objects.create(
        patient=patient, service=service, start=start, end=end, occupied_until=end, status=status, **fields
    )


def future_totals():
    """Every counted appointment around the test's own (future) bookings."""
    today = timezone.localdate()
    return statistics(today.replace(day=1), (today + timedelta(days=62)).replace(day=1)).total


def test_counts_per_month_and_service(patient, service):
    other = Service.objects.create(title="Kontrolle", duration_minutes=30)
    may, june = date(2026, 5, 4), date(2026, 6, 1)
    entry(patient, service, local_dt(may, time(9)), S.CONFIRMED, booked_online=True)
    entry(patient, service, local_dt(may, time(10)), S.NO_SHOW)
    entry(patient, other, local_dt(may, time(11)), S.CANCELLED, booked_online=True)
    # Local midnight belongs to June although it is still May in UTC.
    entry(patient, service, local_dt(june, time(0)), S.DECLINED, booked_online=True)
    entry(patient, service, local_dt(june, time(9)), S.REQUESTED, booked_online=True)
    entry(patient, service, local_dt(date(2026, 6, 20), time(9)), S.CONFIRMED)
    entry(patient, service, local_dt(date(2026, 7, 1), time(0)), S.CONFIRMED)  # outside
    entry(None, None, local_dt(may, time(14)), S.BLOCKED)  # not an appointment

    report = statistics(may.replace(day=1), june, now=NOW)

    def numbers(counts):
        return (counts.attended, counts.no_show, counts.cancelled, counts.declined, counts.unanswered, counts.upcoming)

    assert [(row.month, numbers(row.counts)) for row in report.months] == [
        (date(2026, 5, 1), (1, 1, 1, 0, 0, 0)),
        (date(2026, 6, 1), (0, 0, 0, 1, 1, 1)),
    ]
    assert [(row.service, numbers(row.counts)) for row in report.services] == [
        ("Beratung", (1, 1, 0, 1, 1, 1)),
        ("Kontrolle", (0, 0, 1, 0, 0, 0)),
    ]
    assert (report.total.total, report.total.online, report.total.practice) == (6, 4, 2)
    assert len(report.details) == 3


def test_months_without_appointments_are_listed(patient, service):
    report = statistics(date(2026, 4, 1), date(2026, 6, 1), now=NOW)
    assert [row.month.month for row in report.months] == [4, 5, 6]
    assert report.total.total == 0


def test_rescheduled_not_counted_as_cancelled(patient, service, day):
    boss = staff(PRAXISLEITUNG)
    first = booking.request_appointment(patient, service, local_dt(day, time(9)))
    # The patient changes the open request, the practice confirms, the patient moves it, the practice too.
    second = booking.request_appointment(patient, service, local_dt(day, time(10)), replaces=first)
    booking.confirm(second, by=boss)
    third = booking.request_appointment(patient, service, local_dt(day, time(11)), replaces=second)
    assert (future_totals().total, future_totals().upcoming) == (1, 1)  # an open move is not a second one
    booking.confirm(third, by=boss)
    fourth = booking.reschedule_by_staff(third, local_dt(day, time(9)), by=boss)

    counts = future_totals()
    assert (counts.total, counts.upcoming, counts.cancelled) == (1, 1, 0)
    assert (counts.online, counts.practice) == (1, 0)  # still the appointment booked online

    booking.cancel_by_practice(fourth, by=boss)
    counts = future_totals()
    assert (counts.total, counts.cancelled) == (1, 1)


@pytest.mark.parametrize("end", ["decline", "withdraw", "cancel_both", "staff_moves"])
def test_open_move_is_never_counted_on_its_own(patient, service, day, end):
    boss = staff(PRAXISLEITUNG)
    old = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=boss)
    move = booking.request_appointment(patient, service, local_dt(day, time(10)), replaces=old)
    if end == "decline":
        booking.decline(move, by=boss)
    elif end == "withdraw":
        booking.cancel_by_patient(move, patient)
    elif end == "cancel_both":
        booking.cancel_by_patient(old, patient)
    else:
        booking.reschedule_by_staff(old, local_dt(day, time(11)), by=boss)
    counts = future_totals()
    assert (counts.total, counts.declined, counts.practice) == (1, 0, 1)
    assert counts.cancelled == (1 if end == "cancel_both" else 0)


def test_reception_403(client):
    url = reverse("appointments_statistics")
    client.force_login(staff(EMPFANG))
    # Wagtail answers a missing permission with a redirect to the admin home for normal page views.
    assert client.get(url, headers={"x-requested-with": "XMLHttpRequest"}).status_code == 403
    assert client.get(url, {"export": "csv"}, headers={"x-requested-with": "XMLHttpRequest"}).status_code == 403
    assert url not in client.get(reverse("wagtailadmin_home")).content.decode()
    client.force_login(staff(PRAXISLEITUNG))
    assert client.get(url).status_code == 200
    assert url in client.get(reverse("wagtailadmin_home")).content.decode()


def test_csv_has_no_personal_data(client, patient, service):
    boss = staff(PRAXISLEITUNG)
    service.title = "=Beratung"
    service.save()
    start = local_dt(timezone.localdate().replace(day=1), time(0))
    entry(patient, service, start, S.CONFIRMED, created_by=boss)
    client.force_login(boss)
    response = client.get(reverse("appointments_statistics"), {"export": "csv"})
    assert response["Content-Type"] == "text/csv; charset=utf-8"
    assert "attachment" in response["Content-Disposition"]
    assert response.content.startswith(b"\xef\xbb\xbf")  # Excel reads the umlauts
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";"))
    assert rows[0][:4] == ["Monat", "Terminart", "Stattgefunden", "Nicht erschienen"]
    # A title that looks like a formula stays text in Excel.
    assert rows[1][:3] == [f"{start:%Y-%m}", "'=Beratung", "1"]
    page = client.get(reverse("appointments_statistics")).content.decode()
    for text in (response.content.decode(), page):
        assert "Mustermann" not in text and "max@example.invalid" not in text


def test_period_from_the_address(client, patient, service):
    client.force_login(staff(PRAXISLEITUNG))
    today = timezone.localdate()
    entry(patient, service, local_dt(date(today.year - 2, 3, 2), time(9)), S.CONFIRMED)
    url = reverse("appointments_statistics")

    def months(**query):
        return [row.month for row in client.get(url, query).context["report"].months]

    assert len(months()) == 12 and months()[-1] == today.replace(day=1)
    old = f"{today.year - 2}-03"
    assert months(**{"from": old, "to": old}) == [date(today.year - 2, 3, 1)]
    # Mixed up or unreadable months never end in an error page.
    assert months(**{"from": f"{today.year - 2}-04", "to": old}) == [
        date(today.year - 2, 3, 1),
        date(today.year - 2, 4, 1),
    ]
    assert len(months(**{"from": "9999-99", "to": "x"})) == 12


def test_report_names_the_retention_period(client):
    client.force_login(staff(PRAXISLEITUNG))
    url = reverse("appointments_statistics")
    assert "nach 24 Monaten gelöscht" not in client.get(url).content.decode()
    rules = ScheduleSettings.load()
    rules.appointment_retention_months = 24
    rules.save()
    assert "nach 24 Monaten gelöscht" in client.get(url).content.decode()
