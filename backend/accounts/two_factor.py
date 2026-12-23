"""Two-factor login (TOTP) for practice staff, built on django-otp (ADR 0004).

After the password, staff enter a 6-digit code from an authenticator app. On the first login they
scan a QR code and receive ten single-use backup codes. Until the code is entered, a staff session
reaches only the 2FA pages and logout. Wrong codes count as failed logins (accounts/login_guard.py).
Patients are not affected.
"""

import base64

import segno
from django.conf import settings
from django.contrib.auth import logout
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django_otp import login as otp_login
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice
from django.utils.translation import gettext as _
from wagtail.log_actions import log

from . import login_guard
from .middleware import is_practice_staff

ISSUER_FALLBACK = "MedicalPractice"
BACKUP_CODE_COUNT = 10
TOTP_NAME = "Authenticator-App"
BACKUP_NAME = "Backup-Codes"
# Reachable before the second factor: the 2FA pages, logout, and non-sensitive admin assets
# (the icon sprite is fetched by script and inserted into the page; a redirect would duplicate it).
ALLOWED_PREFIXES = (
    "/cms/2fa/", "/cms/logout/", "/cms/login/", "/cms/sprite/", "/cms/jsi18n/", "/cms-app/", "/static/",
)


def has_confirmed_device(user) -> bool:
    return TOTPDevice.objects.filter(user=user, confirmed=True).exists()


def needs_second_factor(request) -> bool:
    user = getattr(request, "user", None)
    return (
        settings.STAFF_2FA_REQUIRED
        and user is not None
        and is_practice_staff(user)
        and not user.is_verified()
    )


def _safe_next(request, fallback: str) -> str:
    target = request.POST.get("next") or request.GET.get("next") or ""
    if url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()):
        return target
    return fallback


class StaffTwoFactorMiddleware:
    """Placed after ``django_otp.middleware.OTPMiddleware``."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if needs_second_factor(request) and not request.path.startswith(ALLOWED_PREFIXES):
            if request.path.startswith("/api/") or "application/json" in request.headers.get("Accept", ""):
                return JsonResponse(
                    {"code": "two_factor_required", "message": _("Please confirm the sign-in with your code.")},
                    status=403,
                )
            target = "staff_2fa_verify" if has_confirmed_device(request.user) else "staff_2fa_setup"
            return redirect(f"{reverse(target)}?next={request.get_full_path()}")
        return self.get_response(request)


def provisioning_qr_svg(device: TOTPDevice) -> str:
    return segno.make(device.config_url, error="m").svg_inline(scale=5, dark="#1f2933", light="#ffffff")


def secret_text(device: TOTPDevice) -> str:
    key = base64.b32encode(device.bin_key).decode().rstrip("=")
    return " ".join(key[i : i + 4] for i in range(0, len(key), 4))


def create_backup_codes(user) -> list[str]:
    device, _created = StaticDevice.objects.get_or_create(user=user, name=BACKUP_NAME)
    device.token_set.all().delete()
    codes = [StaticToken.random_token() for _index in range(BACKUP_CODE_COUNT)]
    StaticToken.objects.bulk_create(StaticToken(device=device, token=code) for code in codes)
    return codes


def _issuer() -> str:
    return getattr(settings, "PRACTICE_NAME", ISSUER_FALLBACK) or ISSUER_FALLBACK


def setup_view(request):
    """First login: show the QR code, confirm with the first code, then show backup codes once."""
    if not request.user.is_authenticated or not is_practice_staff(request.user):
        return redirect("wagtailadmin_login")
    if has_confirmed_device(request.user):
        return redirect("staff_2fa_verify")
    device = TOTPDevice.objects.filter(user=request.user, confirmed=False).first()
    if device is None:
        device = TOTPDevice.objects.create(user=request.user, name=TOTP_NAME, confirmed=False)
    error = ""
    if request.method == "POST":
        code = request.POST.get("code", "").replace(" ", "")
        if device.verify_token(code):
            with transaction.atomic():
                device.confirmed = True
                device.save(update_fields=["confirmed"])
                codes = create_backup_codes(request.user)
            otp_login(request, device)
            log(instance=request.user, action="accounts.2fa_enabled", user=request.user)
            return render(
                request,
                "accounts/2fa/backup_codes.html",
                {"codes": codes, "next": _safe_next(request, reverse("wagtailadmin_home"))},
            )
        error = _("The code is not correct. Please check the time on your phone and try again.")
    return render(
        request,
        "accounts/2fa/setup.html",
        {
            "qr_svg": provisioning_qr_svg(device),
            "secret": secret_text(device),
            "issuer": _issuer(),
            "error": error,
            "next": _safe_next(request, reverse("wagtailadmin_home")),
        },
    )


def verify_view(request):
    """Every login after the first: enter the code from the app or a backup code."""
    if not request.user.is_authenticated or not is_practice_staff(request.user):
        return redirect("wagtailadmin_login")
    if request.user.is_verified():
        return redirect(_safe_next(request, reverse("wagtailadmin_home")))
    if not has_confirmed_device(request.user):
        return redirect("staff_2fa_setup")
    error = ""
    if request.method == "POST":
        email = request.user.get_username()
        ip = login_guard.client_ip(request)
        if login_guard.is_locked(email, ip):
            logout(request)
            return redirect(f"{reverse('wagtailadmin_login')}?locked=1")
        code = request.POST.get("code", "").replace(" ", "").lower()
        device = _matching_device(request.user, code)
        if device is not None:
            otp_login(request, device)
            if isinstance(device, StaticDevice):
                log(instance=request.user, action="accounts.2fa_backup_code_used", user=request.user)
            return redirect(_safe_next(request, reverse("wagtailadmin_home")))
        login_guard.record_attempt(request, email, user=None, succeeded=False)
        error = _("The code is not correct.")
    return render(
        request,
        "accounts/2fa/verify.html",
        {"error": error, "next": _safe_next(request, reverse("wagtailadmin_home"))},
    )


def _matching_device(user, code: str):
    if not code:
        return None
    for device in TOTPDevice.objects.filter(user=user, confirmed=True):
        if code.isdigit() and device.verify_token(code):
            return device
    for device in StaticDevice.objects.filter(user=user, confirmed=True):
        if device.verify_token(code):
            return device
    return None


def reset_devices(user) -> None:
    """Remove all second factors of ``user``; the next login starts the setup again."""
    TOTPDevice.objects.filter(user=user).delete()
    StaticDevice.objects.filter(user=user).delete()
