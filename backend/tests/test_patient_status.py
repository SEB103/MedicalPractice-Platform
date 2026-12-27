"""Block, unblock and reopen a patient. All people are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import local_dt
from patients import retention
from patients import services as patients
from patients.models import Patient
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
BIRTH = date(1980, 5, 17)


def staff(role, email):
    user = get_user_model().objects.create_user(email, PASSWORD)
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def doctor():
    return staff(PRAXISLEITUNG, "dr.linden@example.invalid")


@pytest.fixture
def reception():
    return staff(EMPFANG, "empfang@example.invalid")


@pytest.fixture
def registration():
    patient = patients.register_from_website(
        email="max@example.invalid", password=PASSWORD, first_name="Max", last_name="Mustermann", birth_date=BIRTH
    )
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    return patient


@pytest.fixture
def approved(registration, doctor):
    return patients.approve(registration, by=doctor)


@pytest.fixture
def appointments(approved):
    """One confirmed appointment, one open request, one in the past."""
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    service = Service.objects.create(title="Beratung", duration_minutes=30)
    today = timezone.localdate()
    return [
        booking.book_by_staff(approved, service, local_dt(today + timedelta(days=5), time(9)), by=None),
        booking.request_appointment(approved, service, local_dt(today + timedelta(days=6), time(9))),
        booking.book_by_staff(approved, service, local_dt(today - timedelta(days=5), time(9)), by=None),
    ]


def statuses(appointments):
    for appointment in appointments:
        appointment.refresh_from_db()
    return [appointment.status for appointment in appointments]


def act(client, patient, action, **data):
    response = client.post(reverse("patients_action", args=[patient.pk, action]), data)
    patient.refresh_from_db()
    return response


def test_unblock_restores_login(client, doctor, approved):
    patients.block(approved, by=doctor)
    assert not client.login(username="max@example.invalid", password=PASSWORD)
    client.force_login(doctor)
    act(client, approved, "unblock")
    assert approved.status == "approved"
    client.logout()
    assert client.login(username="max@example.invalid", password=PASSWORD)
    assert ModelLogEntry.objects.filter(action="patients.unblock").count() == 1


def test_unblock_of_never_approved_returns_to_pending(doctor, registration):
    patients.block(registration, by=doctor)
    patients.unblock(registration, by=doctor)
    registration.refresh_from_db()
    assert registration.status == "pending" and registration.user.is_active


def test_unblock_without_website_account(doctor):
    patient = patients.create_by_staff(by=doctor, first_name="Erika", last_name="Musterfrau", birth_date=BIRTH)
    patients.block(patient, by=doctor)
    patients.unblock(patient, by=doctor)
    assert patient.status == "approved"


def test_block_page_asks_and_cancels_future_appointments_when_chosen(
    client, doctor, approved, appointments, django_capture_on_commit_callbacks
):
    client.force_login(doctor)
    page = client.get(reverse("patients_block", args=[approved.pk])).content.decode()
    assert "2 zukünftige" in page and 'name="cancel_appointments"' in page and "checked" in page
    approved.refresh_from_db()
    assert approved.status == "approved"  # opening the page changes nothing

    mail.outbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        act(client, approved, "block", cancel_appointments="on")
    assert approved.status == "blocked"
    assert statuses(appointments) == ["cancelled", "cancelled", "confirmed"]
    assert len(mail.outbox) == 2
    assert all("http" not in message.body for message in mail.outbox)  # a blocked patient cannot sign in


def test_block_keeps_appointments_without_the_tick(client, doctor, approved, appointments):
    client.force_login(doctor)
    act(client, approved, "block")
    assert approved.status == "blocked"
    assert statuses(appointments) == ["confirmed", "requested", "confirmed"]


def test_reopen_rejected_allows_linking(client, doctor, registration, django_capture_on_commit_callbacks):
    target = patients.create_by_staff(by=doctor, first_name="Max", last_name="Mustermann", birth_date=BIRTH)
    patients.reject(registration, by=doctor)
    client.force_login(doctor)
    mail.outbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        act(client, registration, "reopen")
    assert registration.status == "pending" and mail.outbox == []
    assert patients.link_registration(registration, target, by=doctor).user.email == "max@example.invalid"


def test_old_registration_warns_about_nightly_deletion(client, doctor, registration):
    patients.reject(registration, by=doctor)
    old = timezone.now() - timedelta(days=retention.UNAPPROVED_DAYS + 1)
    Patient.objects.filter(pk=registration.pk).update(created_at=old)
    client.force_login(doctor)
    act(client, registration, "reopen")
    assert "heute Nacht" in client.get(reverse("patients:inspect", args=[registration.pk])).content.decode()


@pytest.mark.parametrize("action", ["unblock", "block"])
def test_reception_cannot_block_or_unblock(client, reception, doctor, approved, action):
    if action == "unblock":
        patients.block(approved, by=doctor)
    before = approved.status
    client.force_login(reception)
    assert client.get(reverse("patients_block", args=[approved.pk])).status_code in (302, 403)
    act(client, approved, action)
    assert approved.status == before


def test_reception_cannot_lift_a_block_by_approving(client, reception, doctor, approved):
    patients.block(approved, by=doctor)
    client.force_login(reception)
    act(client, approved, "approve")
    assert approved.status == "blocked"
    act(client, approved, "reject")
    assert approved.status == "blocked"


def test_reception_can_reopen(client, reception, doctor, registration):
    patients.reject(registration, by=doctor)
    client.force_login(reception)
    act(client, registration, "reopen")
    assert registration.status == "pending"


def test_wrong_status_is_refused(doctor, approved):
    for action in (patients.unblock, patients.reopen):
        with pytest.raises(ValidationError):
            action(approved, by=doctor)


def test_record_offers_the_matching_action(client, doctor, approved):
    client.force_login(doctor)
    url = reverse("patients:inspect", args=[approved.pk])
    assert "Patient sperren" in client.get(url).content.decode()
    patients.block(approved, by=doctor)
    page = client.get(url).content.decode()
    assert "Sperre aufheben" in page and "Patient sperren" not in page
