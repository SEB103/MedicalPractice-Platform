"""Free times for the practice team and undoing a no-show. All people are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import available_slots, local_dt, staff_slots
from appointments.models import Appointment
from patients import services as patients
from practice.models import Closure, ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db
MONDAY = date(2027, 3, 1)


@pytest.fixture
def service():
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def patient():
    return patients.create_by_staff(
        by=None, first_name="Max", last_name="Mustermann", birth_date=date(1980, 5, 17), email="max@example.invalid"
    )


@pytest.fixture
def day():
    return timezone.localdate() + timedelta(days=3)


@pytest.fixture
def reception(client):
    user = get_user_model().objects.create_user("empfang@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=EMPFANG))
    client.force_login(user)
    return client


def past_no_show(patient, service):
    start = timezone.now() - timedelta(days=2)
    appointment = Appointment.objects.create(
        patient=patient,
        service=service,
        status="confirmed",
        start=start,
        end=start + timedelta(minutes=30),
        occupied_until=start + timedelta(minutes=40),
    )
    return booking.mark_no_show(appointment, by=None)


def clock(slots):
    return [timezone.localtime(slot).strftime("%H:%M") for slot in slots]


def ask(client, **params):
    return client.get(reverse("appointments_slots"), params)


def test_staff_slots_include_today_future_only(service):
    now = local_dt(MONDAY, time(10, 20))
    assert clock(staff_slots(service, MONDAY, now=now)) == ["10:30", "10:45", "11:00", "11:15", "11:30"]
    assert staff_slots(service, MONDAY - timedelta(days=1), now=now) == []
    assert available_slots(service, MONDAY, today=MONDAY) == []  # patients: from tomorrow


def test_staff_slots_ignore_horizon_but_not_closures(service, day):
    ScheduleSettings.load()
    ScheduleSettings.objects.update(horizon_days=1)
    assert staff_slots(service, day) and not available_slots(service, day)
    Closure.objects.create(start_date=day, end_date=day)
    assert staff_slots(service, day) == []


def test_moving_frees_every_time_the_move_will_release(service, patient, day):
    old = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    booking.block_time(local_dt(day, time(9, 45)), local_dt(day, time(11)), by=None)
    move = booking.request_appointment(patient, service, local_dt(day, time(11)), replaces=old)
    assert clock(staff_slots(service, day)) == []
    # Both the appointment and its open request end when staff move either; the current start is no change.
    assert clock(staff_slots(service, day, exclude=old)) == ["11:00", "11:15", "11:30"]
    assert clock(staff_slots(service, day, exclude=move)) == ["09:00", "11:15", "11:30"]


def test_slots_endpoint(reception, service, patient, day):
    booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    response = ask(reception, service=service.pk, day=day.isoformat())
    assert response.json()["slots"][:2] == ["09:45", "10:00"]
    assert response["Cache-Control"].startswith("max-age=0")


@pytest.mark.parametrize("params", [{}, {"service": "x", "day": "2027-03-01"}, {"service": "1", "day": "morgen"}])
def test_slots_reject_bad_input(reception, params):
    assert ask(reception, **params).status_code == 400


def test_slots_need_permission(client, service, day):
    params = {"service": service.pk, "day": day.isoformat()}
    assert ask(client, **params).status_code == 302  # login
    client.force_login(get_user_model().objects.create_user("ohne.rechte@example.invalid", "x"))
    assert ask(client, **params).status_code in (302, 403)


def test_pages_offer_the_picker_and_a_plain_field(reception, service, patient, day):
    appointment = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    detail = reception.get(reverse("appointments:inspect", args=[appointment.pk])).content.decode()
    assert "slot-picker.js" in detail and 'type="datetime-local"' in detail
    assert f'data-slot-service="{service.pk}"' in detail and f'data-slot-exclude="{appointment.pk}"' in detail
    add = reception.get(reverse("appointments:add")).content.decode()
    assert "slot-picker.js" in add and 'data-slot-service-input="id_service"' in add


def test_move_accepts_the_browser_date_format(reception, service, patient, day):
    appointment = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    url = reverse("appointments_action", args=[appointment.pk, "reschedule"])
    reception.post(url, {"start": f"{day.isoformat()}T10:15"})
    assert patient.appointments.get(status="confirmed").start == local_dt(day, time(10, 15))


def test_undo_no_show(reception, service, patient, mailoutbox):
    appointment = past_no_show(patient, service)
    page = reception.get(reverse("appointments:inspect", args=[appointment.pk])).content.decode()
    url = reverse("appointments_action", args=[appointment.pk, "undo_no_show"])
    assert url in page
    reception.post(url)
    appointment.refresh_from_db()
    assert appointment.status == "confirmed" and appointment.display_status == "completed"
    assert mailoutbox == []
    with pytest.raises(booking.NotChangeable):
        booking.undo_no_show(appointment, by=None)


def test_undo_no_show_when_time_taken_shows_message(reception, service, patient):
    appointment = past_no_show(patient, service)
    booking.block_time(appointment.start, appointment.end, by=None)
    response = reception.post(reverse("appointments_action", args=[appointment.pk, "undo_no_show"]))
    assert response.status_code == 302
    assert any("anderer Eintrag" in str(message) for message in get_messages(response.wsgi_request))
    appointment.refresh_from_db()
    assert appointment.status == "no_show"
