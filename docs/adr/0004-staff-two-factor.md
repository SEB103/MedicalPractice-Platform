# ADR-0004: Two-factor login for practice staff

Date: 2026-12-22
Status: Accepted

## Context
Staff accounts (Praxisleitung, Empfang) see patient records and appointments. A stolen or guessed password
must not be enough to open the practice admin. Patients are not affected: their portal shows only their
own appointments and stays password-based.

## Options considered
- Ready-made Wagtail wrappers (`wagtail-2fa`, its forks `wagtail-2fa-v6` / `wagtail-2fa-new`, `wagtail-mfa`):
  none states support for Wagtail 7.4 from its maintainers; forks by other authors add supply-chain risk.
- `django-otp` (TOTP and static backup codes, depends only on Django, Unlicense) with an own login step
  for the Wagtail admin, plus `segno` (QR code, no dependencies, BSD) for the setup screen.
- Passkeys/WebAuthn: phishing-resistant, but more moving parts; can be added later.

## Decision
- `django-otp==1.8.1` and `segno==1.6.6`. Every account with admin access (and superusers) must enter a
  6-digit TOTP code after the password; the first login shows a QR code, then ten single-use backup codes.
  No "remember this device".
- `accounts.two_factor.StaffTwoFactorMiddleware` (after `OTPMiddleware`) lets a password-only staff session
  reach only the 2FA pages, logout and non-sensitive admin assets; JSON requests get 403 `two_factor_required`.
- Wrong codes count as failed logins (ADR-independent limits in `accounts/login_guard.py`).
- Praxisleitung resets a team member's second factor in "Benutzer" ("2FA zurücksetzen"); the technical
  administrator uses `manage.py reset_2fa <email>`. Both are logged.
- `STAFF_2FA_REQUIRED=0` is allowed only with `DJANGO_DEBUG=1` (local development); a server refuses to start.

## Consequences
- Each staff member needs an authenticator app on a phone; lost phones need a reset by Praxisleitung.
- Browser tests seed a test-only TOTP key for the fictional e2e staff and log in once per run.
