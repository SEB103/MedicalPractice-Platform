"""Patient self-service: password change, e-mail confirmation, account deletion. All data is fictional."""

import re
from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG
from accounts.tokens import email_verification_token
from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from notifications.live import counts
from patients import services as patients
from patients.models import Patient
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
NEW_PASSWORD = "Neues-Demo-Passwort-2027!"
LINK = re.compile(r"#/email-bestaetigen\?uid=(?P<uid>[^&\s]+)&token=(?P<token>\S+)")


@pytest.fixture(autouse=True)
def _no_throttle_state():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def day():
    candidate = timezone.localdate() + timedelta(days=3)
    return candidate + timedelta(days=(7 - candidate.weekday()) % 7)


def register(email="max@example.invalid", capture=None):
    if capture is None:
        return patients.register_from_website(
            email=email,
            password=PASSWORD,
            first_name="Max",
            last_name="Mustermann",
            birth_date=date(1980, 5, 17),
        )
    with capture(execute=True):
        return register(email)


def logged_in(email="max@example.invalid", password=PASSWORD):
    client = APIClient(enforce_csrf_checks=True)
    client.get(reverse("api-csrf"))
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    response = client.post(reverse("api-login"), {"email": email, "password": password}, format="json")
    assert response.status_code == 200
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    return client


def confirm(user):
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])


# --- Password change -------------------------------------------------------------------------------


def test_password_change_keeps_session_and_ends_others(mailoutbox, django_capture_on_commit_callbacks):
    register()
    other_device = logged_in()
    client = logged_in()
    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            reverse("api-password-change"),
            {"current_password": PASSWORD, "new_password": NEW_PASSWORD},
            format="json",
        )
    assert response.status_code == 204
    assert client.get(reverse("api-me")).status_code == 200
    assert other_device.get(reverse("api-me")).status_code == 401
    [mail] = mailoutbox
    assert mail.subject == "Ihr Passwort wurde geändert" and mail.to == ["max@example.invalid"]
    assert NEW_PASSWORD not in mail.body and "Max" not in mail.body
    logged_in(password=NEW_PASSWORD)


def test_password_change_rejects_wrong_current_or_weak_password():
    register()
    client = logged_in()
    url = reverse("api-password-change")
    wrong = client.post(url, {"current_password": "falsch", "new_password": NEW_PASSWORD}, format="json")
    assert wrong.status_code == 400 and "current_password" in wrong.json()["fields"]
    weak = client.post(url, {"current_password": PASSWORD, "new_password": "12345678"}, format="json")
    assert weak.status_code == 400 and "new_password" in weak.json()["fields"]
    assert get_user_model().objects.get().check_password(PASSWORD)


# --- E-mail confirmation ---------------------------------------------------------------------------


def test_registration_sends_link_that_confirms_once(mailoutbox, django_capture_on_commit_callbacks):
    patient = register(capture=django_capture_on_commit_callbacks)
    [mail] = mailoutbox
    assert mail.subject == "Bitte bestätigen Sie Ihre E-Mail-Adresse" and "Max" not in mail.body
    link = LINK.search(mail.body).groupdict()

    client = APIClient()
    assert client.post(reverse("api-verify-email"), link, format="json").status_code == 204
    patient.user.refresh_from_db()
    assert patient.user.email_verified_at is not None
    again = client.post(reverse("api-verify-email"), link, format="json")
    assert again.status_code == 400 and again.json()["code"] == "invalid_token"
    assert logged_in().get(reverse("api-me")).json()["email_verified"] is True


def test_expired_or_foreign_link_is_invalid(monkeypatch, mailoutbox, django_capture_on_commit_callbacks):
    register(capture=django_capture_on_commit_callbacks)
    link = LINK.search(mailoutbox[0].body).groupdict()
    later = email_verification_token._now() + timedelta(days=4)
    monkeypatch.setattr(email_verification_token, "_now", lambda: later)
    client = APIClient()
    assert client.post(reverse("api-verify-email"), link, format="json").status_code == 400
    bogus = {"uid": "xyz", "token": "abc"}
    assert client.post(reverse("api-verify-email"), bogus, format="json").status_code == 400


def test_unconfirmed_address_gets_no_decision_email_and_staff_is_warned(
    client, mailoutbox, django_capture_on_commit_callbacks
):
    patient = register()
    reception = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    reception.groups.add(Group.objects.get(name=EMPFANG))
    client.force_login(reception)
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(reverse("patients_action", args=[patient.pk, "approve"]), follow=True)
    assert mailoutbox == []
    assert "noch nicht bestätigt" in response.content.decode()
    record = client.get(reverse("patients:inspect", args=[patient.pk])).content.decode()
    assert "E-Mail noch nicht bestätigt" in record


def test_resend_only_for_unconfirmed_and_answers_the_same(mailoutbox, django_capture_on_commit_callbacks):
    register()
    client = logged_in()
    url = reverse("api-verify-email-resend")
    with django_capture_on_commit_callbacks(execute=True):
        first = client.post(url)
    assert first.status_code == 202 and len(mailoutbox) == 1
    confirm(get_user_model().objects.get())
    with django_capture_on_commit_callbacks(execute=True):
        second = client.post(url)
    assert second.status_code == 202 and second.json() == first.json() and len(mailoutbox) == 1


# --- Account deletion ------------------------------------------------------------------------------


def delete(client, password=PASSWORD):
    return client.post(reverse("api-account-delete"), {"password": password}, format="json")


def test_approved_patient_deletes_account_record_stays(service, day, mailoutbox, django_capture_on_commit_callbacks):
    patient = patients.approve(register(), by=None)
    confirm(patient.user)
    requested = booking.request_appointment(patient, service, local_dt(day, time(9)))
    confirmed = booking.book_by_staff(patient, service, local_dt(day, time(10)), by=None)
    client = logged_in()
    mailoutbox.clear()

    with django_capture_on_commit_callbacks(execute=True):
        response = delete(client)
    assert response.status_code == 204
    assert not get_user_model().objects.exists()
    patient.refresh_from_db()
    assert patient.user is None and patient.status == Patient.Status.APPROVED
    statuses = set(Appointment.objects.filter(pk__in=[requested.pk, confirmed.pk]).values_list("status", flat=True))
    assert statuses == {"cancelled"}
    assert ModelLogEntry.objects.filter(action="appointments.patient_cancel").count() == 2
    assert ModelLogEntry.objects.filter(action="patients.account_deleted").count() == 1
    [mail] = mailoutbox  # only the deletion notice, no cancellation e-mails
    assert mail.subject == "Ihr Konto wurde gelöscht" and "Patientenakte" in mail.body
    assert client.get(reverse("api-me")).status_code == 401


def test_pending_registration_is_deleted_completely(mailoutbox, django_capture_on_commit_callbacks):
    register()
    client = logged_in()
    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        assert delete(client).status_code == 204
    assert not Patient.objects.exists() and not get_user_model().objects.exists()
    assert "Registrierungsdaten wurden ebenfalls gelöscht" in mailoutbox[0].body


def test_wrong_password_changes_nothing():
    register()
    response = delete(logged_in(), password="falsch")
    assert response.status_code == 400 and "password" in response.json()["fields"]
    assert Patient.objects.exists() and get_user_model().objects.exists()


def test_staff_cannot_delete_via_api():
    reception = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    reception.groups.add(Group.objects.get(name=EMPFANG))
    response = delete(logged_in("empfang@example.invalid"))
    assert response.status_code == 403
    assert get_user_model().objects.filter(pk=reception.pk).exists()


def test_deleted_account_shows_in_news():
    patient = patients.approve(register(), by=None)
    delete(logged_in())
    reception = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    reception.groups.add(Group.objects.get(name=EMPFANG))
    assert counts(reception)["latest_kind"] == "Konto gelöscht"
    client = APIClient()
    client.force_login(reception)
    html = client.get(reverse("notifications_news")).content.decode()
    assert "Website-Konto gelöscht" in html and reverse("patients:inspect", args=[patient.pk]) in html
