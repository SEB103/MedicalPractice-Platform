"""Patient-facing texts in the patient's language (ADR 0006). All people and addresses are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from appointments import services as booking
from appointments.availability import local_dt
from notifications import ics
from patients import invitations
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"


@pytest.fixture(autouse=True)
def _no_throttle_state():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def sent(mailoutbox, django_capture_on_commit_callbacks):
    def run(action, *args, **kwargs):
        mailoutbox.clear()
        with django_capture_on_commit_callbacks(execute=True):
            action(*args, **kwargs)
        return list(mailoutbox)

    return run


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def monday():
    candidate = timezone.localdate() + timedelta(days=3)
    return candidate + timedelta(days=(7 - candidate.weekday()) % 7)


def register(language, email="max@example.invalid"):
    patient = patients.register_from_website(
        email=email,
        password=PASSWORD,
        first_name="Max",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
        language=language,
    )
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    patients.approve(patient, by=None)
    return patient


def api(language=None):
    client = APIClient(enforce_csrf_checks=True)
    if language:
        client.credentials(HTTP_X_LANGUAGE=language)
    client.get(reverse("api-csrf"))
    token = client.cookies["csrftoken"].value
    client.credentials(HTTP_X_CSRFTOKEN=token, **({"HTTP_X_LANGUAGE": language} if language else {}))
    return client


def test_confirmation_mail_in_english_for_english_user(sent, service, monday):
    patient = register("en")
    appointment = booking.request_appointment(patient, service, local_dt(monday, time(9)))
    [mail] = sent(booking.confirm, appointment, by=None)
    assert mail.subject == "Your appointment is confirmed"
    assert mail.body.startswith("Hello,")
    assert "Monday, " in mail.body and " at 09:00 is confirmed." in mail.body
    assert "Uhr" not in mail.body and "Ihr Praxisteam" not in mail.body
    [(_, calendar, _)] = mail.attachments
    assert "SUMMARY:Appointment · " in calendar


def test_german_user_keeps_german_mail(sent, service, monday):
    patient = register("de")
    appointment = booking.request_appointment(patient, service, local_dt(monday, time(9)))
    [mail] = sent(booking.confirm, appointment, by=None)
    assert mail.subject == "Ihr Termin ist bestätigt"
    assert "Montag, " in mail.body and " um 09:00 Uhr ist bestätigt." in mail.body


def test_invitation_mail_defaults_to_german(sent):
    erika = patients.create_by_staff(
        by=None,
        first_name="Erika",
        last_name="Musterfrau",
        birth_date=date(1975, 1, 2),
        email="erika@example.invalid",
    )
    [mail] = sent(invitations.send_invitation, erika, by=None)
    assert mail.subject == "Einladung zu Ihrem Patientenkonto"
    assert mail.body.startswith("Guten Tag,")


def test_ics_summary_localized(service, monday):
    patient = register("en")
    appointment = booking.request_appointment(patient, service, local_dt(monday, time(9)))
    now = timezone.now()
    assert "SUMMARY:Termin · " in ics.calendar_file(appointment, method="PUBLISH", now=now, language="de")
    english = ics.calendar_file(appointment, method="PUBLISH", now=now, language="en")
    assert "SUMMARY:Appointment · " in english and "Your appointments: " in english


def test_api_error_message_follows_x_language():
    body = {"email": "nobody@example.invalid", "password": "falsch-falsch"}
    english = api("en").post(reverse("api-login"), body, format="json")
    german = api().post(reverse("api-login"), body, format="json")
    assert english.status_code == german.status_code == 400
    assert english.json()["message"] == "E-mail address or password is not correct."
    assert german.json()["message"] == "E-Mail-Adresse oder Passwort ist nicht korrekt."


def test_registration_stores_site_language():
    response = api("en").post(
        reverse("api-register"),
        {
            "email": "lea@example.invalid",
            "password": PASSWORD,
            "first_name": "Lea",
            "last_name": "Beispiel",
            "birth_date": "1990-03-04",
            "privacy_accepted": True,
        },
        format="json",
    )
    assert response.status_code == 202
    assert get_user_model().objects.get(email="lea@example.invalid").language == "en"


def test_login_and_me_update_the_language():
    patient = register("de")
    client = api("en")
    response = client.post(reverse("api-login"), {"email": patient.user.email, "password": PASSWORD}, format="json")
    assert response.status_code == 200 and response.json()["language"] == "en"
    # Login rotates the CSRF token.
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value, HTTP_X_LANGUAGE="en")
    response = client.patch(reverse("api-me"), {"language": "de"}, format="json")
    assert response.status_code == 200 and response.json()["language"] == "de"
    assert client.patch(reverse("api-me"), {"language": "fr"}, format="json").status_code == 400
    patient.user.refresh_from_db()
    assert patient.user.language == "de"
