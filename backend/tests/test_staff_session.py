"""Staff logout after inactivity. All people are fictional."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework.test import APIClient

from accounts import middleware
from accounts.roles import EMPFANG
from patients import services as patients

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
COUNTS = reverse("notifications_counts")


class Clock:
    def __init__(self, monkeypatch):
        self.now = 1_800_000_000.0
        monkeypatch.setattr(middleware, "_now", lambda: self.now)

    def advance(self, minutes):
        self.now += minutes * 60


@pytest.fixture
def clock(monkeypatch):
    return Clock(monkeypatch)


@pytest.fixture
def reception_client(client, clock):
    user = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    user.groups.add(Group.objects.get(name=EMPFANG))
    client.post(reverse("wagtailadmin_login"), {"username": user.email, "password": PASSWORD})
    assert "_auth_user_id" in client.session
    return client


def test_staff_logged_out_after_idle_timeout(reception_client, clock):
    clock.advance(30)
    assert reception_client.get(reverse("wagtailadmin_home")).status_code == 200
    clock.advance(61)
    response = reception_client.get(reverse("wagtailadmin_home"))
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("wagtailadmin_login") + "?next=")
    assert "_auth_user_id" not in reception_client.session


def test_counts_polling_does_not_extend_session(reception_client, clock):
    for _ in range(6):
        clock.advance(10)
        assert reception_client.get(COUNTS).status_code == 200
    clock.advance(10)
    response = reception_client.get(COUNTS, HTTP_ACCEPT="application/json")
    assert response.status_code == 401
    assert response.json()["code"] == "session_expired"


def test_staff_session_expires_at_browser_close(reception_client):
    assert reception_client.session.get_expire_at_browser_close()


def test_patient_session_not_affected_by_staff_timeout(clock, settings):
    patients.approve(
        patients.register_from_website(
            email="max@example.invalid",
            password=PASSWORD,
            first_name="Max",
            last_name="Mustermann",
            birth_date="1980-05-17",
        ),
        by=None,
    )
    client = APIClient()
    client.post(reverse("api-login"), {"email": "max@example.invalid", "password": PASSWORD}, format="json")
    clock.advance(120)
    assert client.get(reverse("api-me")).status_code == 200
    assert not client.session.get_expire_at_browser_close()
    assert settings.SESSION_COOKIE_AGE == 12 * 3600
