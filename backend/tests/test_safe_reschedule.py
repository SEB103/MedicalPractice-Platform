"""Moving a confirmed appointment: it stays valid until the practice decides. All people are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from appointments import services as booking
from appointments.availability import available_slots, local_dt
from appointments.models import Appointment
from notifications.reminders import send_due_reminders
from patients import services as patients
from practice.models import ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def day():
    candidate = timezone.localdate() + timedelta(days=3)
    return candidate + timedelta(days=(7 - candidate.weekday()) % 7)


@pytest.fixture
def patient():
    patient = patients.register_from_website(
        email="max@example.invalid",
        password="Demo-Passwort-2026!",
        first_name="Max",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
        reminders_consent=True,
    )
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    return patients.approve(patient, by=None)


@pytest.fixture
def old(patient, service, day):
    """The confirmed appointment at 09:00."""
    return booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)


@pytest.fixture
def move(patient, service, day, old):
    """The open request to move it to 11:00."""
    return booking.request_appointment(patient, service, local_dt(day, time(11)), replaces=old)


@pytest.fixture
def sent(mailoutbox, django_capture_on_commit_callbacks):
    def run(action, *args, **kwargs):
        mailoutbox.clear()
        with django_capture_on_commit_callbacks(execute=True):
            action(*args, **kwargs)
        return list(mailoutbox)

    return run


def statuses(*appointments):
    return [Appointment.objects.get(pk=appointment.pk).status for appointment in appointments]


def method(mail):
    return [mimetype.rsplit("method=")[-1] for _name, _content, mimetype in mail.attachments]


def make_past(appointment):
    start = timezone.now() - timedelta(days=1)
    Appointment.objects.filter(pk=appointment.pk).update(
        start=start, end=start + timedelta(minutes=30), occupied_until=start + timedelta(minutes=40)
    )
    appointment.refresh_from_db()


def test_confirmed_appointment_keeps_its_time_until_the_decision(old, move, service, day):
    assert statuses(old, move) == ["confirmed", "requested"]
    assert move.replaces_id == old.pk
    assert old.start not in available_slots(service, day)


def test_confirming_the_move_replaces_the_old_appointment(sent, old, move, service, day):
    [mail] = sent(booking.confirm, move, by=None)
    assert statuses(old, move) == ["cancelled", "confirmed"]
    assert old.start in available_slots(service, day)
    assert mail.subject == "Ihr Termin wurde verschoben"
    assert "Wunschtermin bestätigt" in mail.body and "09:00" in mail.body and "11:00" in mail.body
    assert method(mail) == ["PUBLISH"]


def test_confirm_move_is_atomic(old, move, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("database gone")

    monkeypatch.setattr(booking, "_log", broken)
    with pytest.raises(RuntimeError):
        booking.confirm(move, by=None)
    assert statuses(old, move) == ["confirmed", "requested"]


@pytest.mark.parametrize("action", ["decline", "cancel_by_practice"])
def test_refused_move_keeps_the_old_appointment(sent, old, move, action):
    [mail] = sent(getattr(booking, action), move, by=None)
    assert statuses(old)[0] == "confirmed"
    assert "nicht bestätigen" in mail.body and "09:00 Uhr bleibt bestehen" in mail.body
    assert mail.attachments == []  # the calendar entry of the old appointment is still right


def test_withdrawn_move_keeps_the_old_appointment(sent, old, move, patient):
    [mail] = sent(booking.cancel_by_patient, move, patient)
    assert statuses(old, move) == ["confirmed", "cancelled"]
    assert mail.subject == "Ihre Anfrage ist zurückgezogen"
    assert "11:00" in mail.body and "09:00 Uhr bleibt bestehen" in mail.body
    assert mail.attachments == []


def test_cancelling_the_old_appointment_withdraws_the_move(sent, old, move, patient):
    [mail] = sent(booking.cancel_by_patient, old, patient)
    assert statuses(old, move) == ["cancelled", "cancelled"]
    assert "09:00" in mail.body and method(mail) == ["CANCEL"]
    with pytest.raises(booking.NotChangeable):
        booking.confirm(move, by=None)  # stale object, e.g. an admin page opened earlier


@pytest.mark.parametrize("moved_from", ["old", "move"])
def test_new_move_replaces_the_previous_request(old, move, patient, service, day, moved_from):
    ScheduleSettings.objects.update(max_open_requests=1)
    source = {"old": old, "move": move}[moved_from]
    # 10:45 overlaps the previous request (11:00): that time belongs to the patient's own request.
    latest = booking.request_appointment(patient, service, local_dt(day, time(10, 45)), replaces=source)
    assert statuses(old, move, latest) == ["confirmed", "cancelled", "requested"]
    assert latest.replaces_id == old.pk


def test_overlapping_slot_with_own_appointment_not_offered(old, patient, service, day):
    start = local_dt(day, time(9, 15))
    assert start not in available_slots(service, day)
    with pytest.raises(booking.SlotUnavailable):
        booking.request_appointment(patient, service, start, replaces=old)
    assert statuses(old) == ["confirmed"]


def test_past_appointment_is_not_changed_by_the_decision(sent, old, move):
    make_past(old)
    [mail] = sent(booking.confirm, move, by=None)
    assert statuses(old, move) == ["confirmed", "confirmed"]
    assert mail.subject == "Ihr Termin ist bestätigt"


def test_expired_move_never_cancels_the_coming_appointment(old, move):
    make_past(move)
    booking.confirm(move, by=None)
    assert statuses(old) == ["confirmed"]


def test_request_is_moved_as_before(patient, service, day):
    first = booking.request_appointment(patient, service, local_dt(day, time(9)))
    second = booking.request_appointment(patient, service, local_dt(day, time(9, 15)), replaces=first)
    assert statuses(first, second) == ["cancelled", "requested"]


@pytest.mark.parametrize("moved", ["old", "move"])
def test_practice_moves_while_a_move_is_open(sent, old, move, day, moved):
    [mail] = sent(booking.reschedule_by_staff, {"old": old, "move": move}[moved], local_dt(day, time(10)), by=None)
    assert statuses(old, move) == ["cancelled", "cancelled"]
    assert old.patient.appointments.get(status="confirmed").start == local_dt(day, time(10))
    assert "die Praxis hat Ihren Termin verschoben" in mail.body and "09:00" in mail.body


def test_practice_cancels_old_appointment_request_stays_open(sent, old, move):
    sent(booking.cancel_by_practice, old, by=None)
    assert statuses(old, move) == ["cancelled", "requested"]
    [mail] = sent(booking.decline, move, by=None)
    assert "bisheriger Termin bleibt abgesagt" in mail.body


def test_blocking_a_patient_never_promises_a_kept_appointment(sent, patient, service, day):
    late = booking.book_by_staff(patient, service, local_dt(day, time(11)), by=None)
    booking.request_appointment(patient, service, local_dt(day, time(9)), replaces=late)  # earlier: comes first
    mails = sent(booking.cancel_future_by_practice, patient, by=None)
    assert len(mails) == 2 and not any("bleibt bestehen" in mail.body for mail in mails)


def test_reminder_still_sent_for_kept_appointment(old, move, day, mailoutbox):
    mailoutbox.clear()
    send_due_reminders(local_dt(day - timedelta(days=1), time(9)))
    [mail] = mailoutbox
    assert "09:00" in mail.body


def test_api_shows_the_open_move(old, move, patient, django_assert_max_num_queries):
    client = APIClient()
    client.force_authenticate(patient.user)
    with django_assert_max_num_queries(6):
        items = {item["id"]: item for item in client.get(reverse("api-appointments")).json()}
    assert items[old.pk]["pending_move"]["id"] == move.pk
    assert items[old.pk]["pending_move"]["start"] == items[move.pk]["start"]
    assert items[move.pk]["pending_move"] is None and items[move.pk]["replaces"] == old.pk


def test_staff_see_from_and_to(admin_page, old, move):
    page = admin_page(move)
    assert "Verschiebung angefragt" in page and "09:00" in page and "11:00" in page
    assert reverse("appointments:inspect", args=[old.pk]) in page
    assert reverse("appointments:inspect", args=[move.pk]) in admin_page(old)


@pytest.fixture
def admin_page(client):
    staff = get_user_model().objects.create_superuser(email="praxis@example.invalid", password="Praxis-Demo-2026!")
    client.force_login(staff)
    return lambda appointment: client.get(reverse("appointments:inspect", args=[appointment.pk])).content.decode()
