"""Recreate the dedicated browser-test database and seed a fictional practice (Playwright suite).

Guarded twice: it runs only with ``E2E=1`` and only when the configured database name ends in
``_e2e``, so it can never touch a development or real database.
"""

import os
from datetime import date, datetime, time, timedelta

import psycopg
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as appointments
from cms.models import FirstVisit, PracticeContact
from cms.sample_forms import anamnesis_form_pdf
from contact.models import ContactSettings
from patients import services as patients
from practice.demo_website import seed_demo_website
from practice.models import ScheduleSettings, Service, WeeklyWindow

# Test-only credentials for the fictional staff of the e2e practice (see e2e/support/users.ts).
STAFF_PASSWORD = "E2E-nur-lokal-2026!"
# Test-only authenticator key (hex) of both e2e staff accounts; e2e/support/totp.ts derives the codes.
STAFF_TOTP_KEY_HEX = "4532452d6e75722d6c6f6b616c2d323032362121"
STAFF = [
    ("praxis.e2e@example.invalid", "Anna", "Linden", PRAXISLEITUNG),
    ("empfang.e2e@example.invalid", "Paula", "Empfang", EMPFANG),
]
# Two approved website patients for the access checks; only Jana has an appointment (tomorrow 08:00).
PATIENT_PASSWORD = "E2E-Patient-2026!"
PATIENTS = [
    ("jana.e2e@example.invalid", "Jana", "Beispiel", date(1985, 2, 3)),
    ("ben.e2e@example.invalid", "Ben", "Probe", date(1990, 7, 8)),
]


def check_guard(name: str) -> str:
    """Return the database name if this run may destroy it, otherwise raise CommandError."""
    if os.getenv("E2E") != "1":
        raise CommandError("e2e_reset runs only with E2E=1.")
    if not str(name).endswith("_e2e"):
        raise CommandError(f"e2e_reset refuses database '{name}': the name must end with '_e2e'.")
    return name


def recreate_database(name: str) -> None:
    db = settings.DATABASES["default"]
    connection.close()
    with psycopg.connect(
        dbname="postgres",
        user=db["USER"],
        password=db["PASSWORD"],
        host=db["HOST"],
        port=db["PORT"],
        autocommit=True,
    ) as admin:
        admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        admin.execute(f'CREATE DATABASE "{name}"')


def seed_practice() -> None:
    """One 30-minute service, consultation hours every day 08–18, 30 days bookable, two staff."""
    seed_demo_website()
    Service.objects.create(title="Beratung", icon="event", duration_minutes=30, description="Gespräch")
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(8, 0), end=time(18, 0))
    rules = ScheduleSettings.load()
    rules.horizon_days = 30
    rules.save()
    contact = PracticeContact.load()
    contact.phone = "01234 567890"
    contact.address = "Beispielweg 1, 12345 Musterstadt"
    contact.email = "praxis.kontakt@example.invalid"
    contact.save()
    contact_form = ContactSettings.load()
    contact_form.enabled = True
    contact_form.save()
    User = get_user_model()
    for email, first, last, role in STAFF:
        user = User.objects.create_user(email, STAFF_PASSWORD, first_name=first, last_name=last)
        user.groups.add(Group.objects.get(name=role))
        TOTPDevice.objects.create(user=user, name="E2E", key=STAFF_TOTP_KEY_HEX, confirmed=True)
    from django.core.files.base import ContentFile
    from wagtail.documents.models import Document

    form = Document.objects.create(
        title="Anamnesebogen (Muster)", file=ContentFile(anamnesis_form_pdf(), name="anamnesebogen-muster.pdf")
    )
    first_visit = FirstVisit.load()
    first_visit.form_document = form
    first_visit.save()
    service = Service.objects.get()
    for index, (email, first, last, birth) in enumerate(PATIENTS):
        patient = patients.register_from_website(
            email=email, password=PATIENT_PASSWORD, first_name=first, last_name=last, birth_date=birth
        )
        patient.user.email_verified_at = timezone.now()
        patient.user.save(update_fields=["email_verified_at"])
        patients.approve(patient, by=None)
        if index == 0:
            tomorrow = timezone.localdate() + timedelta(days=1)
            start = timezone.make_aware(datetime.combine(tomorrow, time(8, 0)))
            with transaction.atomic():
                appointment = appointments.request_appointment(patient, service, start)
            appointments.confirm(appointment, by=None)


class Command(BaseCommand):
    help = "Browser tests only (E2E=1, database *_e2e): drop, migrate and seed a fictional practice."

    def handle(self, *args, **options):
        name = check_guard(str(settings.DATABASES["default"]["NAME"]))
        recreate_database(name)
        call_command("migrate", verbosity=0)
        seed_practice()
        self.stdout.write(self.style.SUCCESS(f"E2E-Datenbank {name} neu angelegt."))
