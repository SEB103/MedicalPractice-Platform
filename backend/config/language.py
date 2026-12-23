"""Language of the website visitor and of a patient (ADR 0006).

The website sends its current language in the ``X-Language`` header. API answers (error messages,
Django's own validation messages) follow it; e-mails follow the account's stored language.
"""

from django.conf import settings
from django.utils import translation

HEADER = "X-Language"


def supported(value: str | None) -> str | None:
    """``value`` if it is a site language (``de``, ``en``, also ``de-de``), else ``None``."""
    if not value:
        return None
    code = value.strip().lower().split("-")[0]
    return code if code in dict(settings.LANGUAGES) else None


def site_language(request) -> str:
    """The language the visitor uses on the website; German when the request does not say."""
    return supported(request.headers.get(HEADER)) or settings.DEFAULT_SITE_LANGUAGE


def active_language() -> str:
    """The active Django language as a site language (the admin is German unless staff chose English)."""
    return supported(translation.get_language()) or settings.DEFAULT_SITE_LANGUAGE


def patient_language(patient) -> str:
    """Language for e-mails to a patient: the account's choice, German without an account."""
    user = getattr(patient, "user", None)
    return supported(getattr(user, "language", None)) or settings.DEFAULT_SITE_LANGUAGE


class ApiLanguageMiddleware:
    """Activate the visitor's language for ``/api/`` requests; the admin keeps its own language."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith("/api/"):
            return self.get_response(request)
        with translation.override(site_language(request)):
            return self.get_response(request)
