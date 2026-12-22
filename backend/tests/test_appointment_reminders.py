"""Reminder e-mails for confirmed appointments. All people and addresses are fictional."""

from datetime import date, datetime, time, timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from notifications.reminders import send_due_reminders
from patients import services as patients
from practice.models import ScheduleSettings, Service

pytestmark = pytest.mark.django_db
MONDAY = date(2027, 3, 29)  # first Monday after the switch to summer time (28 March 2027)


@pytest.fixture
def service():
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def patient():
    patient = patients.register_from_website(
        email="max@example.invalid", password="Demo-Passwort-2026!", first_name="Max",
        last_name="Mustermann", birth_date=date(1980, 5, 17),
    )
    patient.user.email_verified_at = timezone.now()  # only confirmed addresses get reminders
    patient.user.save()
    return patients.approve(patient, by=None)


def at(day, hour, minute=0):
    return local_dt(day, time(hour, minute))


def book(patient, service, start):
    return booking.book_by_staff(patient, service, start, by=None)


def run(now, mailoutbox, **options):
    mailoutbox.clear()
    result = send_due_reminders(now, **options)
    return result, list(mailoutbox)


def test_reminder_is_sent_once_the_day_before_across_dst(patient, service, mailoutbox):
    appointment = book(patient, service, at(MONDAY, 9))
    sunday = MONDAY - timedelta(days=1)
    assert run(at(sunday, 7, 59), mailoutbox)[1] == []  # quiet hours
    assert run(at(sunday - timedelta(days=1), 12), mailoutbox)[1] == []  # too early

    result, [mail] = run(at(sunday, 8), mailoutbox)
    assert result.sent == 1 and mail.to == ["max@example.invalid"]
    assert "Montag, 29. März 2027 um 09:00 Uhr" in mail.body
    assert "bis Sonntag, 28. März, 23:59 Uhr" in mail.body and "/#/patient/appointments" in mail.body
    assert not any(word in mail.body for word in ("Max", "Mustermann", "Beratung"))
    appointment.refresh_from_db()
    assert appointment.reminder_sent_at == at(sunday, 8)
    assert run(at(sunday, 9), mailoutbox)[1] == []  # never twice


def test_only_confirmed_appointments_of_patients_who_want_them(patient, service, mailoutbox):
    now = at(MONDAY - timedelta(days=1), 10)
    cancelled = book(patient, service, at(MONDAY, 9))
    booking.cancel_by_practice(cancelled, by=None)
    other = patients.create_by_staff(by=None, first_name="Erika", last_name="Musterfrau",
                                     birth_date=date(1975, 1, 2))  # no e-mail address
    book(other, service, at(MONDAY, 10))
    quiet = patients.create_by_staff(by=None, first_name="Eva", last_name="Ruhig",
                                     birth_date=date(1970, 2, 3), email="eva@example.invalid",
                                     reminders_enabled=False)
    book(quiet, service, at(MONDAY, 11))
    assert run(now, mailoutbox)[0].due == 0

    settings = ScheduleSettings.load()
    settings.reminder_days_before = 0
    settings.save()
    book(patient, service, at(MONDAY, 14))
    assert run(now, mailoutbox)[0].due == 0


def test_recent_confirmation_replaces_reminder_and_days_are_configurable(patient, service, mailoutbox):
    late = book(patient, service, at(MONDAY, 9))
    Appointment.objects.filter(pk=late.pk).update(updated_at=at(MONDAY - timedelta(days=1), 9))
    assert run(at(MONDAY - timedelta(days=1), 10), mailoutbox)[0].due == 0

    settings = ScheduleSettings.load()
    settings.reminder_days_before = 2
    settings.save()
    book(patient, service, at(MONDAY, 11))
    assert run(at(MONDAY - timedelta(days=2), 8), mailoutbox)[0].sent == 1


def test_missed_reminder_is_caught_up_with_phone_number_on_the_day(patient, service, mailoutbox):
    book(patient, service, at(MONDAY, 15))
    assert run(at(MONDAY, 13, 30), mailoutbox)[1] == []  # less than two hours ahead
    [mail] = run(at(MONDAY, 10), mailoutbox)[1]
    assert "Online ist das" not in mail.body and "telefonisch" in mail.body


def test_failed_reminder_is_retried_and_dry_run_sends_nothing(patient, service, mailoutbox, settings):
    book(patient, service, at(MONDAY, 9))
    now = at(MONDAY - timedelta(days=1), 10)
    assert run(now, mailoutbox, dry_run=True) == (run(now, mailoutbox, dry_run=True)[0], [])
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST, settings.EMAIL_PORT = "127.0.0.1", 1  # nothing listens here
    result, _ = run(now, mailoutbox)
    assert result.failed == 1 and Appointment.objects.get().reminder_sent_at is None
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    assert run(now + timedelta(minutes=30), mailoutbox)[0].sent == 1


def test_command_reports_counts(capsys):
    call_command("send_appointment_reminders", "--dry-run")
    assert "Fällige Erinnerungen: 0" in capsys.readouterr().out
