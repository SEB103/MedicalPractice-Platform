"""Datenauskunft (Art. 15/20) and erasure on request (Art. 17). All data is fictional."""

import json
from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from patients import services as patients
from patients.models import Patient
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"


def staff(role, email, last_name):
    user = get_user_model().objects.create_user(email, PASSWORD, first_name="Hanna", last_name=last_name)
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def doctor():
    return staff(PRAXISLEITUNG, "leitung@example.invalid", "Leitungsname")


@pytest.fixture
def reception():
    return staff(EMPFANG, "empfang@example.invalid", "Empfangsname")


@pytest.fixture
def service():
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(8), end=time(18))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def patient(doctor):
    """Website registration with confirmed address, approved by the practice."""
    p = patients.register_from_website(
        email="erika@example.invalid",
        password=PASSWORD,
        first_name="Erika",
        last_name="Beispiel",
        birth_date=date(1975, 3, 9),
    )
    p.user.email_verified_at = timezone.now()
    p.user.save(update_fields=["email_verified_at"])
    patients.approve(p, by=doctor)
    p.refresh_from_db()
    return p


def at(days, hour=10):
    return local_dt(timezone.localdate() + timedelta(days=days), time(hour))


@pytest.fixture
def history(patient, service, doctor):
    past = booking.book_by_staff(patient, service, at(-20), by=doctor)
    future = booking.book_by_staff(patient, service, at(5), by=doctor)
    requested = booking.request_appointment(patient, service, at(6, 11))
    booking.decline(requested, by=doctor, reason="Bitte anrufen")
    return past, future, requested


# --- Datenauskunft -------------------------------------------------------------------------------


def test_export_contains_all_sections(client, doctor, patient, history):
    client.force_login(doctor)
    response = client.get(reverse("patients_export", args=[patient.pk]))
    assert response.status_code == 200
    html = response.content.decode()
    for heading in (
        "Stammdaten",
        "Verwaltung durch die Praxis",
        "Website-Konto",
        "Termine",
        "Verlauf",
        "Zwecke, Empfänger und Speicherdauer",
    ):
        assert heading in html
    assert "Beispiel" in html and "09.03.1975" in html and "erika@example.invalid" in html
    assert "Bitte anrufen" in html and "Termin abgelehnt" in html
    assert "Patient freigegeben" in html
    assert "no-store" in response["Cache-Control"]


def test_export_has_no_staff_names(client, doctor, patient, history):
    client.force_login(doctor)
    html = client.get(reverse("patients_export", args=[patient.pk])).content.decode()
    data = client.get(reverse("patients_export", args=[patient.pk]), {"format": "json"}).content.decode()
    for text in (html, data):
        assert "Leitungsname" not in text and "leitung@example.invalid" not in text


def test_json_download(client, doctor, patient, history):
    client.force_login(doctor)
    response = client.get(reverse("patients_export", args=[patient.pk]), {"format": "json"})
    assert response["Content-Type"].startswith("application/json")
    assert response["Content-Disposition"] == f'attachment; filename="datenauskunft-{patient.pk}.json"'
    data = json.loads(response.content)
    assert [t["angelegt_ueber"] for t in data["termine"]] == ["Praxis", "Praxis", "Website"]
    assert {"feld": "Nachname", "wert": "Beispiel"} in data["stammdaten"]


def test_export_logged(client, doctor, patient):
    client.force_login(doctor)
    client.get(reverse("patients_export", args=[patient.pk]), {"format": "json"})
    entry = ModelLogEntry.objects.get(action="patients.data_export")
    assert entry.label == f"Patient #{patient.pk}" and entry.user_id == doctor.pk


def test_empfang_has_no_export_or_erase(client, reception, patient):
    client.force_login(reception)
    record = client.get(reverse("patients:inspect", args=[patient.pk])).content.decode()
    assert "Datenauskunft" not in record and "Patient löschen" not in record
    for name in ("patients_export", "patients_erase"):
        response = client.get(reverse(name, args=[patient.pk]))
        assert response.status_code == 302 and response["Location"].endswith("/cms/")
    assert client.post(reverse("patients_erase", args=[patient.pk]), {"last_name": "Beispiel"}).status_code == 302
    assert Patient.objects.filter(pk=patient.pk).exists()


def test_doctor_sees_buttons(client, doctor, patient):
    client.force_login(doctor)
    record = client.get(reverse("patients:inspect", args=[patient.pk])).content.decode()
    assert reverse("patients_export", args=[patient.pk]) in record
    assert reverse("patients_erase", args=[patient.pk]) in record


# --- Erasure -------------------------------------------------------------------------------------


def test_erase_requires_matching_last_name(client, doctor, patient):
    client.force_login(doctor)
    response = client.post(reverse("patients_erase", args=[patient.pk]), {"last_name": "Falsch"})
    assert response.status_code == 200
    assert "stimmt nicht überein" in response.content.decode()
    assert Patient.objects.filter(pk=patient.pk).exists()


def test_erase_removes_patient_account_and_appointments(
    client, doctor, patient, history, mailoutbox, django_capture_on_commit_callbacks
):
    client.force_login(doctor)
    pk, user_pk = patient.pk, patient.user_id
    appointment_ids = [a.pk for a in history]
    mailoutbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(reverse("patients_erase", args=[pk]), {"last_name": " beispiel "})
    assert response.status_code == 302
    assert not Patient.objects.filter(pk=pk).exists()
    assert not get_user_model().objects.filter(pk=user_pk).exists()
    assert not Appointment.objects.filter(pk__in=appointment_ids).exists()
    # The confirmed future appointment was cancelled first; the patient got the usual e-mail.
    assert [m.to for m in mailoutbox] == [["erika@example.invalid"]]
    assert mailoutbox[0].subject.endswith("Ihr Termin wurde abgesagt")
    assert get_user_model().objects.filter(pk=doctor.pk).exists()


def test_erase_leaves_no_names_in_log(client, doctor, patient, history):
    client.force_login(doctor)
    client.post(reverse("patients_erase", args=[patient.pk]), {"last_name": "Beispiel"})
    final = ModelLogEntry.objects.get(action="patients.erased")
    assert final.label == f"Patient #{patient.pk}"
    for entry in ModelLogEntry.objects.all():
        text = f"{entry.label} {json.dumps(entry.data)}"
        assert "Beispiel" not in text and "Erika" not in text and "erika@example.invalid" not in text


def test_block_times_and_other_patients_untouched(doctor, patient, service):
    from patients.erasure import erase_patient

    other = patients.create_by_staff(by=doctor, first_name="Otto", last_name="Anders", birth_date=date(1990, 1, 1))
    theirs = booking.book_by_staff(other, service, at(4), by=doctor)
    block = booking.block_time(at(4, 14), at(4, 15), by=doctor)
    result = erase_patient(patient, by=doctor)
    assert result.account_deleted
    assert Appointment.objects.filter(pk__in=[theirs.pk, block.pk]).count() == 2


def test_staff_account_never_deleted(doctor, reception):
    from patients.erasure import erase_patient

    p = patients.create_by_staff(by=doctor, first_name="Test", last_name="Fehler", birth_date=date(1990, 1, 1))
    p.user = reception
    p.save(update_fields=["user"])
    assert not erase_patient(p, by=doctor).account_deleted
    assert get_user_model().objects.filter(pk=reception.pk).exists()
