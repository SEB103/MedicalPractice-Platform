"""Server security settings, checked in a fresh interpreter with production-like variables.

The probe touches no database (the CI database has no tables outside the test run).
Never change ``settings.DATABASES`` (or reload settings) inside the test process: pytest-django
drops the database named there at teardown (incident 2026-12-22).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
PROBE = """
import json, django
from django.conf import settings
django.setup()
from django.urls import Resolver404, resolve
names = ["SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE", "SECURE_SSL_REDIRECT", "SECURE_HSTS_SECONDS",
         "SECURE_PROXY_SSL_HEADER", "DJANGO_ADMIN_ENABLED", "CSRF_TRUSTED_ORIGINS", "X_FRAME_OPTIONS"]
result = {name: getattr(settings, name, None) for name in names}
try:
    resolve("/django-admin/")
    result["admin_routed"] = True
except Resolver404:
    result["admin_routed"] = False
print(json.dumps(result))
"""


def probe(**overrides):
    env = {key: value for key, value in os.environ.items() if not key.startswith("DJANGO_")}
    env.update(
        DJANGO_SETTINGS_MODULE="config.settings",
        DJANGO_DEBUG="0",
        DJANGO_SECRET_KEY="test-only-" + "x" * 60,
        DJANGO_ALLOWED_HOSTS="praxis.example.invalid",
        DJANGO_CSRF_TRUSTED_ORIGINS="https://praxis.example.invalid",
        **overrides,
    )
    output = subprocess.run(
        [sys.executable, "-c", PROBE], cwd=BACKEND, env=env, capture_output=True, text=True, check=True
    ).stdout
    return json.loads(output.strip().splitlines()[-1])


def test_production_settings_are_secure():
    result = probe()
    assert result["SESSION_COOKIE_SECURE"] is True
    assert result["CSRF_COOKIE_SECURE"] is True
    assert result["SECURE_SSL_REDIRECT"] is True
    assert result["SECURE_HSTS_SECONDS"] == 3600
    assert result["SECURE_PROXY_SSL_HEADER"] == ["HTTP_X_FORWARDED_PROTO", "https"]
    assert result["CSRF_TRUSTED_ORIGINS"] == ["https://praxis.example.invalid"]
    assert result["X_FRAME_OPTIONS"] == "SAMEORIGIN"


def test_django_admin_hidden_on_server_by_default():
    result = probe()
    assert result["DJANGO_ADMIN_ENABLED"] is False
    assert result["admin_routed"] is False


def test_django_admin_can_be_enabled_explicitly():
    result = probe(DJANGO_ADMIN_ENABLED="1")
    assert result["DJANGO_ADMIN_ENABLED"] is True
    assert result["admin_routed"] is True


@pytest.mark.django_db
def test_admin_pages_contact_no_third_parties(client):
    """No Gravatar images and no Wagtail update check: staff data stays on our server."""
    from django.contrib.auth import get_user_model

    admin = get_user_model().objects.create_superuser(email="drittanbieter@example.invalid", password="x-local-only-9")
    client.force_login(admin)
    html = client.get("/cms/").content.decode()
    assert "gravatar.com" not in html
    assert "releases.wagtail.org" not in html
