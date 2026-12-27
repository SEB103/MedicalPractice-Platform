"""Waiting list for free times. All people and addresses are fictional."""

from datetime import date, datetime, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from appointments import services as booking
from appointments.availability import local_dt
from patients import services as patients
from patients.erasure import erase_patient
from patients.export import patient_data
from practice.models import Service, WeeklyWindow
from waitlist import services as waitlist
from waitlist.models import WaitlistEntry

pytestmark = pytest.mark.django_db
MONDAY = date(2027, 3, 29)
JOINED = datetime(2027, 3, 24, 12, tzinfo=timezone.get_default_timezone())
LIST = reverse("api-waitlist")


def at(day, hour, minute=0):
    return local_dt(day, time(hour, minute))


NOW = at(date(2027, 3, 25), 10)


@pytest.fixture(autouse=True)
def _no_throttle_state():
    cache.clear()


@pytest.fixture
def service():
    """30 minutes, bookable only on Mondays at 9:00 (one person per Monday)."""
    WeeklyWindow.objects.all().delete()
    WeeklyWindow.objects.create(weekday=0, start=time(9), end=time(9, 30))
    return Service.objects.create(title="Beratung", duration_minutes=30)


def patient(name, verified=True):
    record = patients.register_from_website(
        email=f"{name}@example.invalid",
        password="Demo-Passwort-2026!",
        first_name=name.title(),
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
    )
    if verified:
        record.user.email_verified_at = timezone.now()
        record.user.save()
    return patients.approve(record, by=None)


def join(name, service, *, day=MONDAY, until=None, **options):
    """An entry from the time when nothing was free yet."""
    entry = waitlist.join(patient(name, **options), service, day, until or day)
    WaitlistEntry.objects.filter(pk=entry.pk).update(known_starts=[], created_at=JOINED)
    entry.refresh_from_db()
    return entry


def api_client(record):
    api = APIClient()
    api.force_login(record.user)
    return api


@pytest.fixture
def run(mailoutbox):
    """Run the job and return the addresses that got an e-mail."""

    def _run(now):
        mailoutbox.clear()
        waitlist.notify_waiting(now)
        return [mail.to[0].split("@")[0] for mail in mailoutbox]

    return _run


def test_one_slot_notifies_one_then_next_after_four_hours(service, run):
    first, second = join("anna", service), join("bert", service)
    assert run(NOW) == ["anna"]
    first.refresh_from_db()
    assert first.notified_at == NOW
    assert run(NOW + timedelta(hours=3, minutes=45)) == []
    assert run(NOW + timedelta(hours=4)) == ["bert"]
    assert run(NOW + timedelta(hours=9)) == []  # everybody knows
    second.refresh_from_db()
    assert second.notified_at == NOW + timedelta(hours=4)


def test_as_many_people_as_can_be_seen(service, run):
    # 9:00–10:30 with a time every 10 minutes: many start times, but only room for two people.
    WeeklyWindow.objects.update(end=time(10, 30))
    for name in ("anna", "bert", "carl"):
        join(name, service)
    assert run(NOW) == ["anna", "bert"]


def test_other_period_or_type_does_not_wait(service, run):
    join("anna", service)
    join("bert", service, day=MONDAY + timedelta(days=7))
    join("carl", Service.objects.create(title="Kontrolle", duration_minutes=20))
    assert run(NOW) == ["anna", "bert", "carl"]


def test_nothing_free_or_type_no_longer_bookable(service, run):
    entry = join("anna", service)
    taken = booking.book_by_staff(patient("bert"), service, at(MONDAY, 9), by=None)
    assert run(NOW) == []
    booking.cancel_by_practice(taken, by=None)
    Service.objects.update(is_active=False)
    assert run(NOW) == []
    Service.objects.update(is_active=True)
    assert run(NOW) == [entry.patient.user.email.split("@")[0]]


def test_quiet_hours(service, run):
    join("anna", service)
    day = date(2027, 3, 25)
    assert run(at(day, 7, 59)) == [] and run(at(day, 20)) == []
    assert run(at(day, 8)) == ["anna"]


def test_times_the_patient_already_saw_are_not_reported(service, run):
    record = patient("anna")
    waitlist.join(record, service, MONDAY, MONDAY + timedelta(days=7), now=NOW)
    assert run(NOW) == []  # both Mondays were free and shown on the website
    WeeklyWindow.objects.create(weekday=1, start=time(9), end=time(9, 30))
    assert run(NOW) == ["anna"]


def test_wait_further_passes_the_time_on(service, run):
    entry = join("anna", service)
    join("bert", service)
    assert run(NOW) == ["anna"]
    waitlist.wait_further(entry, now=NOW)
    assert run(NOW + timedelta(minutes=15)) == ["bert"]  # and not Anna again


def test_blocked_patient_not_notified(service, run):
    entry = join("anna", service)
    patients.block(entry.patient, by=None)
    assert not WaitlistEntry.objects.exists()
    assert run(NOW) == []


def test_unverified_email_not_notified(service, run):
    join("anna", service, verified=False)
    join("bert", service)
    assert run(NOW) == ["bert"]


def test_failed_mail_is_sent_later_and_takes_no_place(service, run, monkeypatch):
    first = join("anna", service)
    monkeypatch.setattr("waitlist.services.send_now", lambda *args, **kwargs: 1 / 0)
    assert run(NOW) == []
    first.refresh_from_db()
    assert first.notified_at is None
    monkeypatch.undo()
    assert run(NOW + timedelta(minutes=15)) == ["anna"]


def test_mail_names_no_service(service, run, mailoutbox):
    join("anna", service)
    run(NOW)
    [mail] = mailoutbox
    assert "Montag, 29. März 2027" in mail.body and "09:00" in mail.body and "nicht reserviert" in mail.body
    assert "/#/patient/appointments" in mail.body
    assert not any(word in mail.subject + mail.body for word in ("Beratung", "Anna", "Mustermann"))


def test_api_join_list_wait_and_leave(service):
    api, today = api_client(patient("anna")), timezone.localdate()
    period = {"date_from": str(today + timedelta(days=1)), "date_to": str(today + timedelta(days=30))}
    response = api.post(LIST, {"service": service.pk, **period}, format="json")
    assert response.status_code == 201
    [item] = api.get(LIST).json()
    assert item["service"]["title"] == "Beratung" and item["notified_at"] is None
    assert {key: item[key] for key in period} == period and "known_starts" not in item

    WaitlistEntry.objects.update(notified_at=timezone.now())
    response = api.post(reverse("api-waitlist-wait", args=[item["id"]]))
    assert response.status_code == 200 and response.json()["notified_at"] is None
    assert api.delete(reverse("api-waitlist-entry", args=[item["id"]])).status_code == 204
    assert api.get(LIST).json() == []


def test_api_checks_period_type_and_number(service):
    api, today = api_client(patient("anna")), timezone.localdate()

    def post(first, last, **data):
        period = {"date_from": today + timedelta(days=first), "date_to": today + timedelta(days=last)}
        return api.post(LIST, {"service": service.pk, **period, **data}, format="json")

    assert post(5, 4).status_code == 400
    assert post(-3, 0).status_code == 400
    assert post(1, 400).status_code == 400
    hidden = Service.objects.create(title="Alt", duration_minutes=30, is_active=False)
    assert post(1, 5, service=hidden.pk).status_code == 400
    assert [post(1, 5).status_code for _ in range(3)] == [201] * 3
    response = post(1, 5)
    assert response.status_code == 409 and response.json()["code"] == "too_many_waitlist_entries"
    WaitlistEntry.objects.filter(pk=WaitlistEntry.objects.first().pk).update(date_from=today, date_to=today)
    assert post(1, 5).status_code == 201  # a period that is over does not count


def test_other_patients_entry_is_404(service):
    entry = join("anna", service)
    other = api_client(patient("bert"))
    assert other.delete(reverse("api-waitlist-entry", args=[entry.pk])).status_code == 404
    assert other.post(reverse("api-waitlist-wait", args=[entry.pk])).status_code == 404
    assert other.get(LIST).json() == []
    assert APIClient().get(LIST).status_code in (401, 403)
    assert WaitlistEntry.objects.filter(pk=entry.pk).exists()


def test_pending_patient_cannot_join(service):
    record = patients.register_from_website(
        email="neu@example.invalid",
        password="Demo-Passwort-2026!",
        first_name="Neu",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
    )
    assert api_client(record).get(LIST).status_code == 403


def test_export_erase_and_account_deletion_cover_waitlist(service):
    entry = join("anna", service)
    [row] = patient_data(entry.patient)["warteliste"]
    assert row["terminart"] == "Beratung" and row["zeitraum"] == "29.03.2027 – 29.03.2027"
    erase_patient(entry.patient, by=None)
    assert not WaitlistEntry.objects.exists()

    other = join("bert", service)
    patients.delete_own_account(other.patient.user)
    assert not WaitlistEntry.objects.exists()
    other.patient.refresh_from_db()  # the approved record stays


def test_staff_see_the_entry_in_the_patient_record(service, client):
    entry = join("anna", service)
    client.force_login(get_user_model().objects.create_superuser("chef@example.invalid", "Demo-Passwort-2026!"))
    page = client.get(reverse("patients:inspect", args=[entry.patient.pk])).content.decode()
    assert "Warteliste" in page and "29.03.2027 – 29.03.2027" in page
    assert "Warteliste" in client.get(reverse("patients_export", args=[entry.patient.pk])).content.decode()


def test_entries_are_deleted_30_days_after_their_period(service, capsys):
    today = timezone.localdate()
    old, kept = join("anna", service), join("bert", service)
    WaitlistEntry.objects.filter(pk=old.pk).update(date_to=today - timedelta(days=31), date_from=date(2026, 1, 1))
    WaitlistEntry.objects.filter(pk=kept.pk).update(date_to=today - timedelta(days=30), date_from=date(2026, 1, 1))
    call_command("purge_waitlist")
    assert list(WaitlistEntry.objects.all()) == [kept]
    call_command("notify_waitlist")
