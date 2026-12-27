"""Switches for e-mails and the call list of the practice. All people are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import local_dt
from notifications import calls
from notifications.models import CallTask, MessageSettings
from notifications.reminders import send_due_reminders
from patients import services as patients
from patients.export import patient_data
from practice.models import Closure, ScheduleSettings, Service, WeeklyWindow

pytestmark = pytest.mark.django_db
MONDAY = date(2027, 3, 29)
FRIDAY = MONDAY - timedelta(days=3)


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(8), end=time(16))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def reception():
    user = get_user_model().objects.create_user("empfang@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=EMPFANG))
    return user


def switch(**values):
    message_settings = MessageSettings.load()
    for name, value in values.items():
        setattr(message_settings, name, value)
    message_settings.save()


def person(**extra):
    data = {"first_name": "Erika", "last_name": "Musterfrau", "birth_date": date(1975, 1, 2)}
    return patients.create_by_staff(
        by=None, **data | {"phone": "030 23125-001", "email": "erika@example.invalid"} | extra
    )


def at(day, hour=9):
    return local_dt(day, time(hour))


def labels(now=None):
    return [(call.patient.last_name, call.kind) for call in calls.open_calls(now)]


def request(patient, service, day=MONDAY):
    appointment = booking.book_by_staff(patient, service, at(day), by=None)
    type(appointment).objects.filter(pk=appointment.pk).update(status="requested")
    appointment.refresh_from_db()
    return appointment


def test_decision_emails_can_be_switched_off(service, mailoutbox, django_capture_on_commit_callbacks):
    appointment = request(person(), service)
    switch(decision_emails=False)
    with django_capture_on_commit_callbacks(execute=True):
        booking.confirm(appointment, by=None)
    assert mailoutbox == [] and labels() == [("Musterfrau", "appointment_confirmed")]
    booking.cancel_by_practice(appointment, by=None)
    assert labels() == [("Musterfrau", "appointment_cancelled")]  # only the latest news


def test_patient_without_email_is_listed(service):
    booking.confirm(request(person(email=""), service), by=None)
    assert labels() == [("Musterfrau", "appointment_confirmed")]


def test_sent_email_and_booking_on_the_phone_need_no_call(service, mailoutbox, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        booking.confirm(request(person(), service), by=None)
    assert len(mailoutbox) == 2 and labels() == []
    switch(decision_emails=False)
    booking.book_by_staff(person(email=""), service, at(MONDAY, 11), by=None)
    assert labels() == []


def test_failed_email_is_listed(service, monkeypatch, django_capture_on_commit_callbacks):
    appointment = request(person(), service)

    def fail(*args, **kwargs):
        raise OSError("unreachable")

    monkeypatch.setattr("notifications.services.send_now", fail)
    with django_capture_on_commit_callbacks(execute=True):
        booking.confirm(appointment, by=None)
    assert labels() == [("Musterfrau", "appointment_confirmed")]


def test_calls_about_past_or_changed_appointments_disappear(service):
    switch(decision_emails=False)
    patient = person()
    first = request(patient, service)
    booking.confirm(first, by=None)
    booking.reschedule_by_staff(first, at(MONDAY, 14), by=None)
    assert labels() == [("Musterfrau", "appointment_rescheduled")]
    assert labels(at(MONDAY, 15)) == []


def test_reminder_calls_on_the_last_open_day_before(service):
    booking.book_by_staff(person(phone_reminders_enabled=True), service, at(MONDAY), by=None)
    assert labels(at(FRIDAY)) == []  # switched off by default
    switch(reminder_calls=True)
    assert labels(at(FRIDAY - timedelta(days=1))) == []
    assert labels(at(FRIDAY)) == [("Musterfrau", "appointment_reminder")]
    assert labels(at(MONDAY, 10)) == []
    Closure.objects.create(start_date=FRIDAY, end_date=FRIDAY)
    assert labels(at(FRIDAY - timedelta(days=1))) == [("Musterfrau", "appointment_reminder")]
    ScheduleSettings.objects.update(reminder_days_before=0)
    assert labels(at(FRIDAY)) == []


def test_reminder_call_needs_consent_and_replaces_no_email(service):
    switch(reminder_calls=True)
    booking.book_by_staff(person(), service, at(MONDAY, 9), by=None)
    both = person(last_name="Beides", phone_reminders_enabled=True, reminders_enabled=True)
    booking.book_by_staff(both, service, at(MONDAY, 11), by=None)
    assert labels(at(FRIDAY)) == []
    switch(reminder_emails=False)
    assert labels(at(FRIDAY)) == [("Beides", "appointment_reminder")]
    assert send_due_reminders(at(MONDAY - timedelta(days=1), 10)).due == 0


def test_sms_text_names_neither_patient_nor_type(service):
    from cms.models import PracticeContact

    contact = PracticeContact.load()
    contact.phone = "+49 30 23125 000"
    contact.save()
    switch(reminder_calls=True)
    booking.book_by_staff(person(phone_reminders_enabled=True), service, at(MONDAY), by=None)
    [call] = calls.open_calls(at(FRIDAY))
    assert "29. März" in call.sms_text and "09:00" in call.sms_text and "+49 30 23125 000" in call.sms_text
    assert not any(word in call.sms_text for word in ("Erika", "Musterfrau", "Beratung"))
    assert call.tel_url == "tel:03023125001"
    assert call.sms_url.startswith("sms:03023125001?&body=") and " " not in call.sms_url


def test_page_marks_calls_as_done_and_open_again(client, service, reception):
    switch(decision_emails=False, reminder_calls=True)
    booking.confirm(request(person(), service), by=None)
    tomorrow = timezone.localdate() + timedelta(days=1)
    ScheduleSettings.objects.update(reminder_days_before=1)
    reminded = booking.book_by_staff(
        person(last_name="Beispiel", phone_reminders_enabled=True), service, at(tomorrow), by=None
    )
    type(reminded).objects.filter(pk=reminded.pk).update(updated_at=timezone.now() - timedelta(days=9))

    client.force_login(reception)
    url = reverse("notifications_calls")
    page = client.get(url).content.decode()
    assert "Musterfrau" in page and "Beispiel" in page
    assert 'href="tel:03023125001"' in page and page.count('href="sms:') == 1  # SMS only for reminders
    assert client.get(reverse("notifications_counts")).json()["calls"] == 2
    for call in calls.open_calls():
        assert client.post(reverse("notifications_call_action", args=[call.key, "done"])).status_code == 302
    assert calls.open_calls() == [] and len(calls.done_today()) == 2
    for call in calls.done_today():
        client.post(reverse("notifications_call_action", args=[call.key, "reopen"]))
    assert len(calls.open_calls()) == 2


def test_page_needs_the_permission(client):
    client.force_login(get_user_model().objects.create_user("max@example.invalid", "Demo-Passwort-2026!"))
    assert client.get(reverse("notifications_calls")).status_code in (302, 403)
    assert client.post(reverse("notifications_call_action", args=["task-1", "done"])).status_code in (302, 403)


def test_waiting_list_without_email_goes_to_the_call_list(service, mailoutbox):
    from waitlist import services as waitlist
    from waitlist.models import WaitlistEntry

    patient = patients.register_from_website(
        email="max@example.invalid", password="Demo-Passwort-2026!", first_name="Max", last_name="Mustermann",
        birth_date=date(1980, 5, 17), phone="030 23125-002",
    )  # fmt: skip
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    patients.approve(patient, by=None)
    today = timezone.localdate()
    WaitlistEntry.objects.create(
        patient=patient, service=service, date_from=today, date_to=today + timedelta(days=20), known_starts=[]
    )
    switch(waitlist_emails=False)
    mailoutbox.clear()
    waitlist.notify_waiting(local_dt(today, time(10)))
    waitlist.notify_waiting(local_dt(today, time(11)))
    assert mailoutbox == [] and labels() == [("Mustermann", "waitlist_slot")]


def test_old_calls_are_deleted_and_exported(service):
    switch(decision_emails=False)
    patient = person()
    booking.confirm(request(patient, service), by=None)
    [entry] = patient_data(patient)["anrufliste"]
    assert entry["anlass"] and entry["erledigt_am"] == ""
    [call] = calls.open_calls()
    calls.finish(call.key, by=None)
    assert calls.purge() == 0
    CallTask.objects.update(done_at=timezone.now() - timedelta(days=31))
    assert calls.purge() == 1


def test_phone_consent_is_recorded_separately():
    patient = person(phone_reminders_enabled=True)
    assert patient.phone_reminders_consent_at is not None and not patient.reminders_enabled
    patients.set_reminders(patient, False, by=None, channel="phone")
    patient.refresh_from_db()
    assert not patient.phone_reminders_enabled and patient.phone_reminders_consent_at is None


def test_website_only_offers_reminders_the_practice_uses(client):
    def offered():
        return client.get(reverse("api-content")).json()["reminders"]

    assert offered() == {"email": True, "phone": False}
    switch(reminder_emails=False, reminder_calls=True)
    assert offered() == {"email": False, "phone": True}
    ScheduleSettings.load()
    ScheduleSettings.objects.update(reminder_days_before=0)
    assert offered() == {"email": False, "phone": False}
