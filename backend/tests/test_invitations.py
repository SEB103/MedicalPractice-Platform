"""Website invitations for practice-created patients. All people and addresses are fictional."""

import re
from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import signing
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import local_dt
from notifications.live import counts
from patients import invitations
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
ADDRESS = "erika@example.invalid"
LINK = re.compile(r"#/einladung\?token=(\S+)")


@pytest.fixture(autouse=True)
def _no_throttle_state():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def reception():
    user = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    user.groups.add(Group.objects.get(name=EMPFANG))
    return user


@pytest.fixture
def erika(reception):
    return patients.create_by_staff(
        by=reception, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2), email=ADDRESS
    )


def invite(client, reception, patient, capture):
    client.force_login(reception)
    with capture(execute=True):
        return client.post(reverse("patients_invite", args=[patient.pk]), follow=True)


def token_from(mail):
    return LINK.search(mail.body).group(1)


def api():
    client = APIClient(enforce_csrf_checks=True)
    client.get(reverse("api-csrf"))
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    return client


def accept(client, token, password=PASSWORD, privacy=True):
    return client.post(
        reverse("api-invitation-accept"),
        {"token": token, "password": password, "privacy_accepted": privacy},
        format="json",
    )


def test_staff_invites_practice_patient(client, reception, erika, mailoutbox, django_capture_on_commit_callbacks):
    response = invite(client, reception, erika, django_capture_on_commit_callbacks)
    assert "Einladung gesendet." in response.content.decode()
    [mail] = mailoutbox
    assert mail.to == [ADDRESS] and mail.subject == "Einladung zu Ihrem Patientenkonto"
    assert "Erika" not in mail.body and "Musterfrau" not in mail.body
    erika.refresh_from_db()
    assert erika.invited_at is not None
    assert ADDRESS not in signing.b64_decode(token_from(mail).split(":")[0].encode()).decode()
    assert ModelLogEntry.objects.filter(action="patients.invite").count() == 1
    assert api().post(reverse("api-invitation"), format="json", data={"token": token_from(mail)}).json() == {
        "email": ADDRESS
    }


def test_resend_invalidates_old_link(client, reception, erika, mailoutbox, django_capture_on_commit_callbacks):
    invite(client, reception, erika, django_capture_on_commit_callbacks)
    invite(client, reception, erika, django_capture_on_commit_callbacks)
    old, new = (token_from(mail) for mail in mailoutbox)
    assert api().post(reverse("api-invitation"), format="json", data={"token": old}).status_code == 400
    assert api().post(reverse("api-invitation"), format="json", data={"token": new}).status_code == 200


def test_cannot_invite_without_email_with_account_or_existing_login(reception, erika):
    no_email = patients.create_by_staff(
        by=reception, first_name="Jonas", last_name="Beispiel", birth_date=date(1985, 3, 4)
    )
    assert "E-Mail-Adresse" in invitations.can_invite(no_email)
    get_user_model().objects.create_user(ADDRESS.upper(), PASSWORD)
    assert "bereits ein Website-Konto" in invitations.can_invite(erika)
    with pytest.raises(invitations.InvitationError):
        invitations.send_invitation(erika, by=reception)


def test_changed_email_or_blocked_patient_invalidates_link(reception, erika):
    invitations.send_invitation(erika, by=reception)
    token = invitations.invitation_token(erika)
    erika.email = "erika.neu@example.invalid"
    erika.save()
    with pytest.raises(invitations.InvitationError):
        invitations.patient_for_token(token)

    erika.email = ADDRESS
    erika.save()
    invitations.patient_for_token(token)  # valid again with the original address
    patients.block(erika, by=reception)
    with pytest.raises(invitations.InvitationError):
        invitations.patient_for_token(token)


def test_link_expires_after_seven_days(monkeypatch, reception, erika):
    invitations.send_invitation(erika, by=reception)
    token = invitations.invitation_token(erika)
    real_time = signing.time.time
    monkeypatch.setattr(signing.time, "time", lambda: real_time() + 8 * 24 * 3600)
    with pytest.raises(invitations.InvitationError):
        invitations.patient_for_token(token)


def test_accept_creates_linked_confirmed_account_and_signs_in(reception, erika):
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    service = Service.objects.create(title="Beratung", duration_minutes=30)
    day = timezone.localdate() + timedelta(days=3)
    day += timedelta(days=(7 - day.weekday()) % 7)
    booking.book_by_staff(erika, service, local_dt(day, time(9)), by=reception)
    invitations.send_invitation(erika, by=reception)

    client = api()
    response = accept(client, invitations.invitation_token(erika))
    assert response.status_code == 200
    assert response.json()["patient"]["status"] == "approved"
    assert response.json()["email_verified"] is True
    erika.refresh_from_db()
    assert erika.user.email == ADDRESS and erika.account_linked_at is not None
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    assert len(client.get(reverse("api-appointments")).json()) == 1


def test_second_accept_or_bad_token_is_invalid(reception, erika):
    invitations.send_invitation(erika, by=reception)
    token = invitations.invitation_token(erika)
    assert accept(api(), token).status_code == 200
    again = accept(api(), token)
    assert again.status_code == 400 and again.json()["code"] == "invalid_token"
    assert accept(api(), "kaputt").json()["code"] == "invalid_token"
    assert get_user_model().objects.filter(email=ADDRESS).count() == 1


def test_accept_conflict_when_address_registered_meanwhile(reception, erika):
    invitations.send_invitation(erika, by=reception)
    token = invitations.invitation_token(erika)
    patients.register_from_website(
        email=ADDRESS, password=PASSWORD, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2)
    )
    response = accept(api(), token)
    assert response.status_code == 409 and response.json()["code"] == "account_exists"
    erika.refresh_from_db()
    assert erika.user is None


def test_weak_password_or_missing_privacy_rejected(reception, erika):
    invitations.send_invitation(erika, by=reception)
    token = invitations.invitation_token(erika)
    weak = accept(api(), token, password="12345678")
    assert weak.status_code == 400 and "password" in weak.json()["fields"]
    no_privacy = accept(api(), token, privacy=False)
    assert no_privacy.status_code == 400 and "privacy_accepted" in no_privacy.json()["fields"]
    assert not get_user_model().objects.filter(email=ADDRESS).exists()


def test_accepted_invitation_shows_in_news(client, reception, erika):
    invitations.send_invitation(erika, by=reception)
    accept(api(), invitations.invitation_token(erika))
    assert counts(reception)["latest_kind"] == "Einladung angenommen"
    client.force_login(reception)
    html = client.get(reverse("notifications_news")).content.decode()
    assert "Einladung angenommen" in html and "Musterfrau, Erika" in html
