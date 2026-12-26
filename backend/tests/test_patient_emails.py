"""E-mails about practice decisions. All people and addresses are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.db import transaction
from django.urls import reverse
from django.utils import timezone, translation

from appointments import services as booking
from appointments.availability import local_dt
from cms.models import PracticeContact
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
ACCOUNT = "max@example.invalid"


@pytest.fixture
def sent(mailoutbox, django_capture_on_commit_callbacks):
    """Run an action like a committed request and return the e-mails it caused."""

    def run(action, *args, **kwargs):
        mailoutbox.clear()
        with django_capture_on_commit_callbacks(execute=True):
            action(*args, **kwargs)
        return list(mailoutbox)

    return run


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def day():
    candidate = timezone.localdate() + timedelta(days=3)
    return candidate + timedelta(days=(7 - candidate.weekday()) % 7)


def register():
    """A website registration whose address is already confirmed (confirmation: test_self_service)."""
    patient = patients.register_from_website(
        email=ACCOUNT,
        password="Demo-Passwort-2026!",
        first_name="Max",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
    )
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    return patient


def by_practice(email=""):
    return patients.create_by_staff(
        by=None, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2), email=email
    )


def test_registration_decisions_are_sent_once(sent):
    patient = register()
    [approved] = sent(patients.approve, patient, by=None)
    assert approved.to == [ACCOUNT] and "/#/anmelden" in approved.body
    assert sent(patients.approve, patient, by=None) == []
    [rejected] = sent(patients.reject, patient, by=None)
    assert "nicht freigeben" in rejected.body and "Mustermann" not in rejected.body
    assert sent(patients.block, patient, by=None) == []


def test_linked_account_is_told_at_the_account_address(sent):
    target = by_practice(email="alt@example.invalid")
    [mail] = sent(patients.link_registration, register(), target, by=None)
    assert mail.to == [ACCOUNT] and "freigegeben" in mail.body


def test_appointment_decisions_reveal_only_date_and_time(sent, service, day):
    patient = patients.approve(register(), by=None)

    def request(hour):
        return booking.request_appointment(patient, service, local_dt(day, time(hour)))

    first, second = request(9), request(10)
    with translation.override("en"), timezone.override("UTC"):  # staff settings do not matter
        [confirmed] = sent(booking.confirm, first, by=None)
    [declined] = sent(booking.decline, second, by=None, reason="Vertraulicher Hinweis")
    [moved] = sent(booking.reschedule_by_staff, first, local_dt(day, time(11)), by=None)
    current = patient.appointments.get(status="confirmed")
    [cancelled] = sent(booking.cancel_by_practice, current, by=None)

    assert f"Montag, {day.day}. " in confirmed.body and "um 09:00 Uhr" in confirmed.body
    assert "Hinweis der Praxis" in declined.body
    assert "Bisher:" in moved.body and "09:00" in moved.body and "11:00" in moved.body
    assert "abgesagt" in cancelled.body
    for mail in (confirmed, declined, moved, cancelled):
        text = mail.subject + mail.body
        assert mail.to == [ACCOUNT]
        assert not any(word in text for word in ("Max", "Mustermann", "Beratung", "Vertraulich"))


def test_patient_without_account_gets_phone_number_instead_of_link(sent, service, day):
    contact = PracticeContact.load()
    contact.phone = "+49 30 23125 000"
    contact.save()
    patient = by_practice(email="erika@example.invalid")
    [mail] = sent(booking.book_by_staff, patient, service, local_dt(day, time(9)), by=None)
    assert mail.to == ["erika@example.invalid"]
    assert contact.phone in mail.body and "/#/" not in mail.body


def test_no_email_without_address_for_blocks_past_or_patient_requests(sent, service, day):
    start = local_dt(day, time(9))
    assert sent(booking.book_by_staff, by_practice(), service, start, by=None) == []
    later = local_dt(day, time(11))
    assert sent(booking.block_time, later, later + timedelta(minutes=30), by=None) == []
    patient = patients.approve(register(), by=None)
    past = timezone.now() - timedelta(days=2)
    assert sent(booking.book_by_staff, patient, service, past, by=None) == []
    assert sent(booking.request_appointment, patient, service, local_dt(day, time(10))) == []
    # A patient's own cancellation is confirmed by e-mail (with a calendar remove file, see test_calendar_files).
    [confirmation] = sent(booking.cancel_by_patient, patient.appointments.get(status="requested"), patient)
    assert confirmation.subject == "Ihre Absage ist eingegangen"


def test_rolled_back_decision_sends_nothing(sent):
    patient = register()

    def fail_after_approval():
        with pytest.raises(RuntimeError), transaction.atomic():
            patients.approve(patient, by=None)
            raise RuntimeError

    assert sent(fail_after_approval) == []


def test_mail_failure_keeps_decision_and_logs_no_address(settings, caplog, django_capture_on_commit_callbacks):
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST, settings.EMAIL_PORT = "127.0.0.1", 1  # nothing listens here
    patient = register()
    with django_capture_on_commit_callbacks(execute=True):
        patients.approve(patient, by=None)
    patient.refresh_from_db()
    assert patient.status == "approved" and patient.email_failed
    assert "registration_approved" in caplog.text and ACCOUNT not in caplog.text


@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_admin_shows_warning_when_mail_fails(client, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST, settings.EMAIL_PORT = "127.0.0.1", 1
    patient = register()
    client.force_login(get_user_model().objects.create_superuser("tech@example.invalid", "x"))
    response = client.post(reverse("patients_action", args=[patient.pk, "approve"]))
    texts = [str(message) for message in get_messages(response.wsgi_request)]
    assert any("E-Mail konnte nicht gesendet werden" in text for text in texts)
