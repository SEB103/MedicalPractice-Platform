"""Calendar files (.ics) in patient e-mails and as download. All people and addresses are fictional."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from appointments import services as booking
from appointments.availability import local_dt
from cms.models import PracticeContact
from notifications import ics
from notifications.reminders import send_due_reminders
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"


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
def contact():
    practice = PracticeContact.load()
    practice.address = "Lindenstraße 5, 10115 Berlin; Hinterhaus"
    practice.phone = "+49 30 1234567"
    practice.save()
    return practice


def approved(email="max@example.invalid"):
    patient = patients.register_from_website(
        email=email,
        password=PASSWORD,
        first_name="Max",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
        reminders_consent=True,
    )
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    return patients.approve(patient, by=None)


def attachment(mail):
    [(name, content, mimetype)] = mail.attachments
    assert name == "termin.ics"
    return content, mimetype


def unfold(content):
    return content.replace("\r\n ", "")


def field(content, name):
    return next(line.split(":", 1)[1] for line in unfold(content).split("\r\n") if line.startswith(name + ":"))


def test_confirmation_mail_has_publish_file_without_personal_data(
    service, day, contact, mailoutbox, django_capture_on_commit_callbacks
):
    patient = approved()
    request = booking.request_appointment(patient, service, local_dt(day, time(9)))
    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        booking.confirm(request, by=None)
    content, mimetype = attachment(mailoutbox[0])
    assert mimetype == "text/calendar; method=PUBLISH"
    assert "angehängten Datei" in mailoutbox[0].body
    assert field(content, "METHOD") == "PUBLISH" and field(content, "STATUS") == "CONFIRMED"
    assert field(content, "DTSTART") == local_dt(day, time(9)).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    assert field(content, "SUMMARY") == "Termin · Praxis Linden"
    assert field(content, "LOCATION") == "Lindenstraße 5\\, 10115 Berlin\\; Hinterhaus"
    assert not any(word in unfold(content) for word in ("Max", "Mustermann", "Beratung"))
    assert all(len(line.encode()) <= 75 for line in content.split("\r\n"))


def test_moves_keep_one_event_id_with_growing_sequence(service, day, mailoutbox, django_capture_on_commit_callbacks):
    first = booking.book_by_staff(approved(), service, local_dt(day, time(9)), by=None)
    with django_capture_on_commit_callbacks(execute=True):
        second = booking.reschedule_by_staff(first, local_dt(day, time(10)), by=None)
    with django_capture_on_commit_callbacks(execute=True):
        booking.reschedule_by_staff(second, local_dt(day, time(11)), by=None)
    files = [attachment(mail)[0] for mail in mailoutbox]
    assert {field(f, "UID") for f in files} == {f"appointment-{first.pk}@localhost"}
    assert field(files[-1], "DTSTART").endswith("00Z")
    sequences = [int(field(f, "SEQUENCE")) for f in files]
    assert sequences == sorted(sequences)


def test_practice_and_patient_cancellation_send_remove_file(
    service, day, mailoutbox, django_capture_on_commit_callbacks
):
    patient = approved()
    by_practice = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    by_patient = booking.book_by_staff(patient, service, local_dt(day, time(10)), by=None)
    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        booking.cancel_by_practice(by_practice, by=None)
        booking.cancel_by_patient(by_patient, patient)
    practice_mail, patient_mail = mailoutbox
    assert patient_mail.subject == "Ihre Absage ist eingegangen"
    for mail, appointment in ((practice_mail, by_practice), (patient_mail, by_patient)):
        content, mimetype = attachment(mail)
        assert mimetype.endswith("method=CANCEL")
        assert field(content, "STATUS") == "CANCELLED"
        assert field(content, "UID") == f"appointment-{appointment.pk}@localhost"


def test_declined_move_of_a_request_removes_old_entry(service, day, mailoutbox, django_capture_on_commit_callbacks):
    patient = approved()
    old = booking.request_appointment(patient, service, local_dt(day, time(9)))
    plain = booking.request_appointment(patient, service, local_dt(day, time(11)))
    move = booking.request_appointment(patient, service, local_dt(day, time(10)), replaces=old)
    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        booking.decline(plain, by=None)
        booking.decline(move, by=None)
    plain_mail, move_mail = mailoutbox
    assert plain_mail.attachments == []
    content, _ = attachment(move_mail)
    assert field(content, "METHOD") == "CANCEL" and field(content, "UID") == f"appointment-{old.pk}@localhost"
    assert "bisheriger Termin bleibt abgesagt" in move_mail.body


def test_reminder_uses_original_event_id(service, mailoutbox, django_capture_on_commit_callbacks):
    monday = date(2027, 3, 29)
    first = booking.book_by_staff(approved(), service, local_dt(monday, time(9)), by=None)
    moved = booking.reschedule_by_staff(first, local_dt(monday, time(10)), by=None)
    mailoutbox.clear()
    send_due_reminders(local_dt(monday - timedelta(days=1), time(9)))
    [mail] = mailoutbox
    assert field(attachment(mail)[0], "UID") == f"appointment-{first.pk}@localhost"
    assert moved.replaces_id == first.pk


def test_long_text_is_folded():
    line = "DESCRIPTION:" + "ä" * 60
    folded = ics._fold(line)
    assert all(len(part.encode()) <= 75 for part in folded.split("\r\n"))
    assert folded.replace("\r\n ", "") == line


# --- Download -------------------------------------------------------------------------------------


def logged_in(email):
    client = APIClient()
    client.login(email=email, password=PASSWORD)
    return client


def test_owner_downloads_file_others_get_404(service, day):
    owner = approved()
    approved("lena@example.invalid")
    appointment = booking.book_by_staff(owner, service, local_dt(day, time(9)), by=None)
    url = reverse("api-appointment-calendar", args=[appointment.pk])

    response = logged_in("max@example.invalid").get(url)
    assert response.status_code == 200
    assert response["Content-Type"] == "text/calendar; charset=utf-8"
    assert 'filename="termin.ics"' in response["Content-Disposition"]
    assert "BEGIN:VEVENT" in response.content.decode()

    assert logged_in("lena@example.invalid").get(url).status_code == 404
    assert APIClient().get(url).status_code == 401


def test_cancelled_or_past_appointment_has_no_file(service, day):
    patient = approved()
    cancelled = booking.book_by_staff(patient, service, local_dt(day, time(9)), by=None)
    booking.cancel_by_practice(cancelled, by=None)
    client = logged_in("max@example.invalid")
    assert client.get(reverse("api-appointment-calendar", args=[cancelled.pk])).status_code == 404

    past = booking.book_by_staff(patient, service, local_dt(day, time(10)), by=None)
    past.start = timezone.make_aware(datetime(2020, 1, 6, 9))
    past.end = past.start + timedelta(minutes=30)
    past.occupied_until = past.end
    past.save()
    assert client.get(reverse("api-appointment-calendar", args=[past.pk])).status_code == 404
