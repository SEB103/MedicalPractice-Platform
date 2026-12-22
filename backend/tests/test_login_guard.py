"""Login attempt limits and the staff login report. All people and addresses are fictional."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts import login_guard
from accounts.models import LoginAttempt
from accounts.roles import EMPFANG, PRAXISLEITUNG

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
DOCTOR = "praxis@example.invalid"
IP_A = "203.0.113.10"
IP_B = "198.51.100.20"


@pytest.fixture(autouse=True)
def _clear_cache():
    from django.core.cache import cache

    cache.clear()


def staff(role, email):
    user = get_user_model().objects.create_user(email, PASSWORD)
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def doctor():
    return staff(PRAXISLEITUNG, DOCTOR)


def admin_login(client, email, password, ip):
    return client.post(
        reverse("wagtailadmin_login"), {"username": email, "password": password}, REMOTE_ADDR=ip
    )


def logged_in(client):
    return "_auth_user_id" in client.session


def fail(client, times, ip, email=DOCTOR):
    for _ in range(times):
        admin_login(client, email, "falsch", ip)


def test_five_failures_lock_pair_for_15_minutes(client, doctor, monkeypatch):
    fail(client, 5, IP_A)
    admin_login(client, DOCTOR, PASSWORD, IP_A)
    assert not logged_in(client)

    later = timezone.now() + timedelta(minutes=16)
    monkeypatch.setattr(login_guard, "_now", lambda: later)
    admin_login(client, DOCTOR, PASSWORD, IP_A)
    assert logged_in(client)


def test_lock_is_per_ip(client, doctor):
    fail(client, 5, IP_A)
    admin_login(client, DOCTOR, PASSWORD, IP_B)
    assert logged_in(client)


def test_twenty_failures_from_one_ip_lock_ip(client, doctor):
    for number in range(20):
        admin_login(client, f"unbekannt{number}@example.invalid", "falsch", IP_A)
    admin_login(client, DOCTOR, PASSWORD, IP_A)
    assert not logged_in(client)


def test_client_ip_uses_forwarded_for_only_behind_trusted_proxy(settings):
    factory = RequestFactory()
    request = factory.get("/", REMOTE_ADDR="10.0.0.2", HTTP_X_FORWARDED_FOR="1.2.3.4, 10.0.0.9")
    settings.TRUSTED_PROXY_COUNT = 0
    assert login_guard.client_ip(request) == "10.0.0.2"
    settings.TRUSTED_PROXY_COUNT = 1
    assert login_guard.client_ip(request) == "10.0.0.9"
    settings.TRUSTED_PROXY_COUNT = 2
    assert login_guard.client_ip(request) == "1.2.3.4"
    short = factory.get("/", REMOTE_ADDR="10.0.0.2")
    assert login_guard.client_ip(short) == "10.0.0.2"


def test_wagtail_login_locked_shows_generic_error(client, doctor):
    wrong = admin_login(client, DOCTOR, "falsch", IP_A)
    fail(client, 4, IP_A)
    locked = admin_login(client, DOCTOR, PASSWORD, IP_A)
    assert locked.status_code == wrong.status_code == 200
    assert locked.context["form"].errors == wrong.context["form"].errors


def test_api_login_respects_lock():
    get_user_model().objects.create_user("max@example.invalid", PASSWORD)
    client = APIClient()
    payload = {"email": "max@example.invalid", "password": "falsch"}
    for _ in range(5):
        client.post(reverse("api-login"), payload, format="json", REMOTE_ADDR=IP_A)
    response = client.post(
        reverse("api-login"), {**payload, "password": PASSWORD}, format="json", REMOTE_ADDR=IP_A
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_credentials"
    assert LoginAttempt.objects.filter(channel="api", succeeded=False).count() == 6


def test_attempts_store_hash_not_email(client, doctor):
    fail(client, 1, IP_A, email="Jemand@Example.invalid")
    attempt = LoginAttempt.objects.get()
    assert "example" not in attempt.identifier_hash.lower()
    assert attempt.identifier_hash == login_guard.identifier_hash("jemand@example.invalid")
    assert attempt.channel == "admin"


def test_login_report_staff_only(client, doctor):
    reception = staff(EMPFANG, "empfang@example.invalid")
    admin_login(client, "empfang@example.invalid", PASSWORD, IP_A)
    response = client.get(reverse("login_report"))
    assert response.status_code in (302, 403)

    client.logout()
    admin_login(client, DOCTOR, PASSWORD, IP_B)
    response = client.get(reverse("login_report"))
    assert response.status_code == 200
    html = response.content.decode()
    assert reception.get_full_name() in html
    assert "203.0.113.0" in html
    assert IP_A not in html


def test_purge_login_attempts_keeps_recent(doctor):
    old = LoginAttempt.objects.create(identifier_hash="a" * 64, succeeded=False, channel="admin")
    LoginAttempt.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=91))
    LoginAttempt.objects.create(identifier_hash="b" * 64, succeeded=False, channel="admin")
    call_command("purge_login_attempts")
    assert list(LoginAttempt.objects.values_list("identifier_hash", flat=True)) == ["b" * 64]
