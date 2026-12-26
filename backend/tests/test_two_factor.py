"""Two-factor login for practice staff. All people are fictional."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse
from django_otp.oath import totp
from django_otp.plugins.otp_static.models import StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework.test import APIClient

from accounts import two_factor
from accounts.roles import EMPFANG, PRAXISLEITUNG
from patients import services as patients

pytestmark = [pytest.mark.django_db, pytest.mark.two_factor]
PASSWORD = "Demo-Passwort-2026!"
IP = "203.0.113.10"


def staff(role, email):
    user = get_user_model().objects.create_user(email, PASSWORD, first_name="Test", last_name=role)
    user.groups.add(Group.objects.get(name=role))
    return user


def password_login(client, user):
    client.post(reverse("wagtailadmin_login"), {"username": user.email, "password": PASSWORD}, REMOTE_ADDR=IP)
    assert "_auth_user_id" in client.session


def current_code(device: TOTPDevice) -> str:
    return f"{totp(device.bin_key, step=device.step, t0=device.t0, digits=device.digits):06d}"


def enrolled(user) -> TOTPDevice:
    device = TOTPDevice.objects.create(user=user, name="App", confirmed=True)
    two_factor.create_backup_codes(user)
    return device


@pytest.fixture
def reception():
    return staff(EMPFANG, "empfang@example.invalid")


@pytest.fixture
def doctor():
    return staff(PRAXISLEITUNG, "praxis@example.invalid")


def test_staff_without_device_redirected_to_setup(client, reception):
    password_login(client, reception)
    response = client.get(reverse("wagtailadmin_home"))
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("staff_2fa_setup"))


def test_setup_confirms_device_and_shows_backup_codes_once(client, reception):
    password_login(client, reception)
    page = client.get(reverse("staff_2fa_setup"))
    assert page.status_code == 200 and "<svg" in page.content.decode()
    device = TOTPDevice.objects.get(user=reception, confirmed=False)
    response = client.post(reverse("staff_2fa_setup"), {"code": current_code(device)})
    assert response.status_code == 200
    assert len(response.context["codes"]) == 10
    device.refresh_from_db()
    assert device.confirmed
    assert client.get(reverse("wagtailadmin_home")).status_code == 200


def test_password_only_session_cannot_open_admin_pages(client, reception):
    enrolled(reception)
    password_login(client, reception)
    response = client.get("/cms/patients/")
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("staff_2fa_verify"))
    counts = client.get(reverse("notifications_counts"), HTTP_ACCEPT="application/json")
    assert counts.status_code == 403
    assert counts.json()["code"] == "two_factor_required"


def test_icon_sprite_reachable_before_second_factor(client, reception):
    enrolled(reception)
    password_login(client, reception)
    response = client.get("/cms/sprite/")
    assert response.status_code == 200 and "<svg" in response.content.decode()


def test_valid_totp_grants_access_and_keeps_next(client, reception):
    device = enrolled(reception)
    password_login(client, reception)
    response = client.post(reverse("staff_2fa_verify"), {"code": current_code(device), "next": "/cms/patients/"})
    assert response.status_code == 302 and response["Location"] == "/cms/patients/"
    assert client.get("/cms/patients/").status_code == 200


def test_verify_rejects_foreign_next_url(client, reception):
    device = enrolled(reception)
    password_login(client, reception)
    response = client.post(
        reverse("staff_2fa_verify"), {"code": current_code(device), "next": "https://evil.example.invalid/"}
    )
    assert response["Location"] == reverse("wagtailadmin_home")


def test_backup_code_works_once(client, reception):
    enrolled(reception)
    code = StaticToken.objects.filter(device__user=reception).first().token
    password_login(client, reception)
    assert client.post(reverse("staff_2fa_verify"), {"code": code}).status_code == 302
    client.logout()
    password_login(client, reception)
    response = client.post(reverse("staff_2fa_verify"), {"code": code})
    assert response.status_code == 200 and response.context["error"]


def test_wrong_codes_lock_like_passwords(client, reception):
    device = enrolled(reception)
    password_login(client, reception)
    for _ in range(4):
        client.post(reverse("staff_2fa_verify"), {"code": "000000"}, REMOTE_ADDR=IP)
    # 4 wrong codes + 0 wrong passwords: one more failure reaches the limit of 5.
    client.post(reverse("staff_2fa_verify"), {"code": "000001"}, REMOTE_ADDR=IP)
    response = client.post(reverse("staff_2fa_verify"), {"code": current_code(device)}, REMOTE_ADDR=IP)
    assert response.status_code == 302 and "locked=1" in response["Location"]
    assert "_auth_user_id" not in client.session


def test_praxisleitung_can_reset_team_member_2fa(client, doctor, reception):
    doctor_device = enrolled(doctor)
    enrolled(reception)
    password_login(client, doctor)
    client.post(reverse("staff_2fa_verify"), {"code": current_code(doctor_device)})
    listing = client.get(reverse("wagtailusers_users:index"))
    assert reverse("staff_2fa_reset", args=[reception.pk]) in listing.content.decode()
    assert reverse("staff_2fa_reset", args=[doctor.pk]) not in listing.content.decode()
    response = client.post(reverse("staff_2fa_reset", args=[reception.pk]))
    assert response.status_code == 302
    assert not TOTPDevice.objects.filter(user=reception).exists()


def test_empfang_cannot_reset_2fa(client, doctor, reception):
    enrolled(doctor)
    device = enrolled(reception)
    password_login(client, reception)
    client.post(reverse("staff_2fa_verify"), {"code": current_code(device)})
    response = client.post(reverse("staff_2fa_reset", args=[doctor.pk]))
    # Wagtail turns PermissionDenied in admin views into a redirect to the dashboard.
    assert response.status_code == 302 and response["Location"] == reverse("wagtailadmin_home")
    assert TOTPDevice.objects.filter(user=doctor).exists()


def test_reset_command(reception):
    enrolled(reception)
    call_command("reset_2fa", "EMPFANG@example.invalid")
    assert not TOTPDevice.objects.filter(user=reception).exists()


def test_patient_api_unaffected():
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
    assert client.get(reverse("api-appointments")).status_code == 200
