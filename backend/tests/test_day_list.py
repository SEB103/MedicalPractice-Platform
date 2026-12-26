"""Printable day list for the reception desk. All data is fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"


@pytest.fixture
def reception():
    user = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    user.groups.add(Group.objects.get(name=EMPFANG))
    return user


@pytest.fixture
def day():
    return timezone.localdate() + timedelta(days=4)


@pytest.fixture
def booked(reception, day):
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(0), end=time(23, 59))
    service = Service.objects.create(title="Vorsorge", duration_minutes=30)
    anna = patients.create_by_staff(
        by=reception, first_name="Anna", last_name="Früh", birth_date=date(1970, 2, 1), phone="0301234"
    )
    late = patients.create_by_staff(by=reception, first_name="Ben", last_name="Spät", birth_date=date(1985, 6, 7))
    gone = patients.create_by_staff(by=reception, first_name="Cora", last_name="Abgesagt", birth_date=date(1990, 1, 1))
    first = booking.book_by_staff(anna, service, local_dt(day, time(0, 15)), by=reception)
    # 23:45 Berlin is the previous/next UTC date: it still belongs to this day, 23:45 the day before does not.
    booking.book_by_staff(late, service, local_dt(day, time(23, 15)), by=reception)
    booking.book_by_staff(late, service, local_dt(day - timedelta(days=1), time(23, 30)), by=reception)
    cancelled = booking.book_by_staff(gone, service, local_dt(day, time(10)), by=reception)
    booking.cancel_by_practice(cancelled, by=reception)
    booking.block_time(local_dt(day, time(12)), local_dt(day, time(13)), by=reception)
    requested = booking.request_appointment(late, service, local_dt(day, time(15)))
    return first, requested


def test_day_list_shows_only_that_day_in_berlin_time(client, reception, day, booked):
    client.force_login(reception)
    response = client.get(reverse("appointments_day_list", args=[day.isoformat()]))
    html = response.content.decode()
    assert response.status_code == 200
    assert html.count("Spät, Ben") == 2  # 23:15 and the 15:00 request, not the evening before
    assert html.index("00:15") < html.index("12:00") < html.index("15:00") < html.index("23:15")
    assert "Früh, Anna" in html and "01.02.1970" in html and "0301234" in html and "Vorsorge" in html
    assert "noch nicht bestätigt" in html and "geblockt" in html
    assert "Vertraulich" in html


def test_day_list_hides_cancelled_and_declined(client, reception, day, booked):
    first, requested = booked
    booking.decline(requested, by=reception)
    client.force_login(reception)
    html = client.get(reverse("appointments_day_list", args=[day.isoformat()])).content.decode()
    assert "Abgesagt, Cora" not in html
    assert "noch nicht bestätigt" not in html


def test_day_list_requires_admin_access(client, day):
    url = reverse("appointments_day_list", args=[day.isoformat()])
    assert "/cms/login/" in client.get(url)["Location"]
    patient = get_user_model().objects.create_user("patient@example.invalid", PASSWORD)
    client.force_login(patient)
    assert client.get(url).status_code in (302, 403)
    assert "Vertraulich" not in client.get(url).content.decode()


def test_day_list_bad_date_is_404(client, reception):
    client.force_login(reception)
    assert client.get("/cms/calendar/day/2027-13-40/print/").status_code == 404


def test_links_on_dashboard_and_calendar(client, reception):
    client.force_login(reception)
    # The calendar hides weekend days without consultation hours; the test must pass on those days, too.
    WeeklyWindow.objects.create(weekday=timezone.localdate().weekday(), start=time(9), end=time(12))
    url = reverse("appointments_day_list", args=[timezone.localdate().isoformat()])
    assert url in client.get("/cms/").content.decode()
    assert url in client.get(reverse("appointments_calendar")).content.decode()
