"""Settings for development, tests and the server; everything that differs comes from the environment.

Without ``DJANGO_DEBUG=1`` the secure server values apply. Server settings are described in
``deployment/.env.prod.example`` and checked with ``manage.py check --deploy``.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "development-only-insecure-secret-not-for-real-use"
    else:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set unless DJANGO_DEBUG=1.")

ALLOWED_HOSTS = [
    host.strip() for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "django.contrib.postgres",
    "accounts",
    "patients",
    "practice",
    "appointments",
    "cms",
    "contact",
    "notifications",
    "operations",
    "texts",
    "waitlist",
    "wagtail.contrib.settings",
    "wagtail.contrib.forms",
    "wagtail.contrib.redirects",
    "wagtail.embeds",
    "wagtail.sites",
    "accounts.apps.PracticeUsersAppConfig",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "wagtail.admin",
    "wagtail",
    "modelcluster",
    "taggit",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "config.language.ApiLanguageMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "accounts.middleware.StaffIdleTimeoutMiddleware",
    "accounts.two_factor.StaffTwoFactorMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "wagtail.contrib.redirects.middleware.RedirectMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# PostgreSQL is the only configured database: CI cannot silently fall back to SQLite.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "medicalpractice_dev"),
        "USER": os.getenv("POSTGRES_USER", "medicalpractice"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "127.0.0.1"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
}

# Shared by all gunicorn processes, so request limits are counted once per server and not once per
# process. The table is created by migration accounts.0006; expired rows are purged every night.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
        "OPTIONS": {"MAX_ENTRIES": 10_000},
    }
}

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["accounts.backends.ThrottledModelBackend"]

# Failed-login limits (accounts/login_guard.py). Behind a reverse proxy set TRUSTED_PROXY_COUNT
# to the number of proxies so the client address comes from X-Forwarded-For.
LOGIN_LOCK_FAILURES = 5
LOGIN_LOCK_IP_FAILURES = 20
LOGIN_LOCK_MINUTES = 15
LOGIN_ATTEMPT_RETENTION_DAYS = 90
TRUSTED_PROXY_COUNT = int(os.getenv("TRUSTED_PROXY_COUNT", "0"))

# Sessions: staff are logged out after inactivity and when the browser closes
# (accounts/middleware.py); patients stay logged in for DJANGO_SESSION_AGE_HOURS.
STAFF_IDLE_TIMEOUT_MINUTES = int(os.getenv("STAFF_IDLE_TIMEOUT_MINUTES", "60"))
STAFF_IDLE_PASSIVE_PATHS = ["/cms/notifications/counts/", "/cms-app/"]
SESSION_COOKIE_AGE = int(os.getenv("DJANGO_SESSION_AGE_HOURS", "12")) * 3600

# Two-factor login for all practice staff (accounts/two_factor.py, ADR 0004). It can only be switched
# off for local development; a server (DJANGO_DEBUG=0) refuses to start without it.
STAFF_2FA_REQUIRED = os.getenv("STAFF_2FA_REQUIRED", "1") == "1"
if not STAFF_2FA_REQUIRED and not DEBUG:
    raise ImproperlyConfigured("STAFF_2FA_REQUIRED=0 is only allowed with DJANGO_DEBUG=1.")
OTP_TOTP_ISSUER = os.getenv("PRACTICE_NAME", "Praxis Linden")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.SessionAuthentication401"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "config.api_errors.api_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "auth": os.getenv("API_AUTH_THROTTLE_RATE", "10/min"),
        "availability": os.getenv("API_AVAILABILITY_THROTTLE_RATE", "60/min"),
        "contact": os.getenv("API_CONTACT_THROTTLE_RATE", "5/hour"),
    },
    # Same source for the client address as the login limits (never a header the client can invent).
    "NUM_PROXIES": TRUSTED_PROXY_COUNT,
}
SPECTACULAR_SETTINGS = {
    "TITLE": "MedicalPractice API",
    "VERSION": "1",
    "SERVE_INCLUDE_SCHEMA": False,
    "PREPROCESSING_HOOKS": ["config.api_schema.only_public_api"],
}

# Links in e-mails and in the admin point to the Quasar website (config/site.py).
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:9000").rstrip("/")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "praxis@example.invalid")
# Sends through the mailbox entered in the admin; without one through the server settings below (ADR 0008).
EMAIL_BACKEND = "notifications.mail.PracticeEmailBackend"
if DEBUG and not os.getenv("EMAIL_HOST"):
    SERVER_EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
else:
    # Local development: Mailpit from deployment/compose.dev.yml (EMAIL_HOST=127.0.0.1, port 1025).
    SERVER_EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.getenv("EMAIL_HOST", "localhost")
    EMAIL_PORT = int(os.getenv("EMAIL_PORT", "25"))
    EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "0" if DEBUG else "1") == "1"
    EMAIL_TIMEOUT = 10  # Staff actions send e-mails directly: never hang on an unreachable server.

# System status (operations app): technical problems are reported to ALERT_EMAIL (empty = no e-mail).
# Only the scheduler container sees the backup folder; empty = the backup is not checked.
ALERT_EMAIL = os.getenv("ALERT_EMAIL", "")
BACKUP_STATUS_FILE = os.getenv("BACKUP_STATUS_FILE", "")
OFFSITE_STATUS_FILE = os.getenv("OFFSITE_STATUS_FILE", "")  # encrypted copy outside the server (ADR 0007)

LANGUAGE_CODE = "de-de"
TIME_ZONE = "Europe/Berlin"
USE_I18N = True
# Interface texts (ADR 0006): English is the source language, German the translation; the website
# shows German unless the visitor chooses English. Catalog files live in i18n/catalog/.
LANGUAGES = [("en", "English"), ("de", "Deutsch")]
SOURCE_LANGUAGE = "en"
DEFAULT_SITE_LANGUAGE = "de"
TEXT_CATALOG_DIR = Path(os.getenv("TEXT_CATALOG_DIR", BASE_DIR.parent / "i18n" / "catalog"))
# Admin labels are English in code (gettext) with a German translation in locale/de (compiled .mo is
# committed). The admin is German unless a staff member picks English in their account settings.
LOCALE_PATHS = [BASE_DIR / "locale"]
WAGTAILADMIN_PERMITTED_LANGUAGES = [("de", "Deutsch"), ("en", "English")]
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = Path(os.getenv("DJANGO_STATIC_ROOT", BASE_DIR / "staticfiles"))
MEDIA_URL = "media/"
MEDIA_ROOT = Path(os.getenv("DJANGO_MEDIA_ROOT", BASE_DIR / "media"))

# Logs go to stdout (Docker collects and rotates them). No request bodies are logged; error
# messages must never contain patient data.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": os.getenv("DJANGO_LOG_LEVEL", "INFO")},
    "loggers": {"django.request": {"level": "WARNING", "propagate": True}},
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 1 only after deployment/go-live.sh succeeded: Caddy then lets search engines index the website.
SITE_PUBLIC = os.getenv("SITE_PUBLIC", "0") == "1"

# Shown in the admin title, sidebar and login page.
PRACTICE_NAME = os.getenv("PRACTICE_NAME", "Praxis Linden")
WAGTAIL_SITE_NAME = PRACTICE_NAME  # the admin title adds a translated "Administration" (practice_admin_name)
WAGTAILADMIN_BASE_URL = os.getenv("WAGTAILADMIN_BASE_URL", "http://localhost:8000")
WAGTAILDOCS_EXTENSIONS = ["pdf", "docx", "txt", "odt"]
# Privacy: the admin must not contact third parties. Without these, every admin page sends a hash of
# the staff e-mail to gravatar.com and the dashboard asks releases.wagtail.org for new versions.
WAGTAIL_GRAVATAR_PROVIDER_URL = None
WAGTAIL_ENABLE_UPDATE_CHECK = False
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10_000

# Security headers and cookies. With DJANGO_DEBUG=0 (server) HTTPS is required; local development
# and the browser tests run over plain HTTP with DJANGO_DEBUG=1.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "SAMEORIGIN"  # Wagtail shows page previews in an iframe of the admin
CSRF_TRUSTED_ORIGINS = [
    origin.strip() for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()
]
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.getenv("DJANGO_SSL_REDIRECT", "1") == "1"
    SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]  # container health check over plain HTTP
    # Start low on a new server; raise to 31536000 (one year) once HTTPS is verified.
    SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "3600"))
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Subdomains (e.g. mail) of a practice domain are not necessarily HTTPS-only: opt in per domain.
    SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("DJANGO_HSTS_INCLUDE_SUBDOMAINS", "0") == "1"
    SECURE_HSTS_PRELOAD = os.getenv("DJANGO_HSTS_PRELOAD", "0") == "1"

# Deliberate deviations from `check --deploy`: W019 SAMEORIGIN is needed for Wagtail previews;
# W005/W021 subdomain HSTS and preload are opt-in per domain (see above).
SILENCED_SYSTEM_CHECKS = ["security.W019", "security.W005", "security.W021"]

# Django's own admin is only for the technical administrator; on a server it is off by default.
DJANGO_ADMIN_ENABLED = os.getenv("DJANGO_ADMIN_ENABLED", "1" if DEBUG else "0") == "1"
