"""A patient changes the e-mail address of the account. All people and addresses are fictional."""

import re
from datetime import date, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from wagtail.models import ModelLogEntry

from accounts import tokens
from accounts.roles import EMPFANG
from cms.models import PracticeContact
from patients import services as patients

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
OLD, NEW = "max@example.invalid", "max.neu@example.invalid"
LINK = re.compile(r"#/email-aendern\?token=(\S+)")
CHANGE, CONFIRM = reverse("api-email-change"), reverse("api-email-change-confirm")


@pytest.fixture(autouse=True)
def _no_throttle_state():
    cache.clear()


def register(email=OLD, verified=True):
    patient = patients.register_from_website(
        email=email, password=PASSWORD, first_name="Max", last_name="Mustermann", birth_date=date(1980, 5, 17)
    )
    if verified:
        patient.user.email_verified_at = timezone.now()
        patient.user.save(update_fields=["email_verified_at"])
    return patient


def login(email=OLD, password=PASSWORD):
    client = APIClient(enforce_csrf_checks=True)
    client.get(reverse("api-csrf"))
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    response = client.post(reverse("api-login"), {"email": email, "password": password}, format="json")
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    return client if response.status_code == 200 else None


@pytest.fixture
def post(mailoutbox, django_capture_on_commit_callbacks):
    """POST and return (response, mails sent by it)."""

    def run(client, url, data):
        mailoutbox.clear()
        with django_capture_on_commit_callbacks(execute=True):
            response = client.post(url, data, format="json")
        return response, list(mailoutbox)

    return run


@pytest.fixture
def ask(post):
    """Ask for the change and return the token from the e-mail."""

    def run(client, new=NEW):
        response, [mail] = post(client, CHANGE, {"new_email": new, "password": PASSWORD})
        assert response.status_code == 202 and mail.to == [new.lower()]
        assert "Max" not in mail.body and OLD not in mail.body
        return LINK.search(mail.body).group(1)

    return run


def confirm(token):
    return APIClient().post(CONFIRM, {"token": token}, format="json")


def test_old_address_works_until_confirmed(ask):
    patient = register()
    token = ask(login(), "Max.Neu@Example.invalid")
    patient.refresh_from_db()
    assert patient.email == patient.user.email == OLD
    assert login(OLD) and not login(NEW)

    assert confirm(token).status_code == 204
    patient.refresh_from_db()
    assert patient.email == patient.user.email == NEW
    assert patient.user.email_verified_at is not None
    assert login(NEW) and not login(OLD)
    assert ModelLogEntry.objects.filter(action="patients.email_changed", object_id=patient.pk).count() == 1


def test_the_session_stays_signed_in(ask):
    register()
    client = login()
    confirm(ask(client))
    assert client.get(reverse("api-me")).json()["email"] == NEW


def test_wrong_password(post):
    register()
    response, mails = post(login(), CHANGE, {"new_email": NEW, "password": "falsch"})
    assert response.status_code == 400 and "password" in response.json()["fields"] and mails == []


def test_taken_address_same_answer_no_mail(post):
    register()
    register(NEW)
    client = login()
    taken, mails = post(client, CHANGE, {"new_email": NEW.upper(), "password": PASSWORD})
    assert mails == []
    free, mails = post(client, CHANGE, {"new_email": "frei@example.invalid", "password": PASSWORD})
    assert len(mails) == 1
    assert (taken.status_code, taken.json()) == (free.status_code, free.json())


def test_same_or_invalid_address_is_rejected(post):
    register()
    client = login()
    for address in (OLD.upper(), "keine-adresse"):
        response, mails = post(client, CHANGE, {"new_email": address, "password": PASSWORD})
        assert response.status_code == 400 and "new_email" in response.json()["fields"] and mails == []


def test_two_users_same_address_second_confirm_fails(ask):
    register()
    register("ben@example.invalid")
    first, second = ask(login()), ask(login("ben@example.invalid"))
    assert confirm(first).status_code == 204
    response = confirm(second)
    assert response.status_code == 400 and response.json()["code"] == "invalid_token"
    assert get_user_model().objects.filter(email="ben@example.invalid").exists()


def test_token_single_use(ask):
    """Also not again after the patient has gone back to the old address."""
    register()
    token = ask(login())
    assert confirm(token).status_code == 204
    assert confirm(token).status_code == 400
    assert confirm(ask(login(NEW), OLD)).status_code == 204
    assert confirm(token).status_code == 400


def test_token_expires_after_a_day(ask, monkeypatch):
    register()
    token = ask(login())
    monkeypatch.setattr(tokens, "EMAIL_CHANGE_VALID_FOR", timedelta(seconds=-1))
    assert confirm(token).status_code == 400


def test_changed_token_and_changed_password_are_rejected(ask):
    patient = register()
    token = ask(login())
    assert confirm(token[:-2] + "xx").status_code == 400
    assert confirm("unsinn").status_code == 400
    patient.user.set_password("Neues-Demo-Passwort-2027!")
    patient.user.save()
    assert confirm(token).status_code == 400


def test_blocked_patient_cannot_confirm(ask):
    patient = patients.approve(register(), by=None)
    token = ask(login())
    patients.block(patient, by=None)
    assert confirm(token).status_code == 400


def test_old_address_is_informed(ask, post):
    contact = PracticeContact.load()
    contact.phone = "01234 567890"
    contact.save()
    register()
    token = ask(login())
    response, [mail] = post(APIClient(), CONFIRM, {"token": token})
    assert response.status_code == 204
    assert mail.to == [OLD] and mail.subject == "Ihre E-Mail-Adresse wurde geändert"
    assert "01234 567890" in mail.body and NEW not in mail.body and "Max" not in mail.body


def test_wrong_address_at_registration_can_be_corrected(ask):
    patient = register("tippfehler@example.invalid", verified=False)
    assert confirm(ask(login("tippfehler@example.invalid"))).status_code == 204
    patient.user.refresh_from_db()
    assert patient.user.email_verified_at is not None


def test_staff_account_rejected(post):
    user = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    user.groups.add(Group.objects.get(name=EMPFANG))
    client = APIClient()
    client.force_authenticate(user)
    response, mails = post(client, CHANGE, {"new_email": NEW, "password": PASSWORD})
    assert response.status_code == 403 and mails == []


def test_visitor_cannot_ask():
    assert APIClient().post(CHANGE, {"new_email": NEW, "password": PASSWORD}, format="json").status_code == 401
