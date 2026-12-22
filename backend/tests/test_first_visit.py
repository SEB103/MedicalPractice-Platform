"""First-visit hint and blank questionnaire (download only). All data is fictional."""

import re
from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.urls import reverse
from django.utils import timezone
from wagtail.documents.models import Document

from accounts.roles import PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import local_dt
from appointments.models import Appointment
from cms.models import FORM_MAX_BYTES, FirstVisit
from cms.sample_forms import QUESTIONS, anamnesis_form_pdf
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"


def document(name="anamnesebogen.pdf", content=None):
    return Document.objects.create(title="Anamnesebogen", file=ContentFile(content or anamnesis_form_pdf(), name=name))


@pytest.fixture
def service():
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(0, 0), end=time(23, 59))
    return Service.objects.create(title="Sprechstunde", duration_minutes=20)


def website_patient(email="tom@example.invalid"):
    patient = patients.register_from_website(
        email=email, password=PASSWORD, first_name="Tom", last_name="Testmann", birth_date=date(1980, 5, 6)
    )
    get_user_model().objects.filter(pk=patient.user_id).update(email_verified_at=timezone.now())
    patient.refresh_from_db()
    patients.approve(patient, by=None)
    return patient


def test_sample_form_is_a_valid_blank_pdf():
    pdf = anamnesis_form_pdf()
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
    xref = int(re.search(rb"startxref\n(\d+)", pdf).group(1))
    assert pdf[xref:].startswith(b"xref")
    offsets = [int(o) for o in re.findall(rb"(\d{10}) 00000 n", pdf)]
    assert all(re.match(rb"\d+ 0 obj", pdf[o:]) for o in offsets)
    assert b"/Count 2" in pdf
    for question, _ in QUESTIONS[:3]:
        assert question.split("(")[0].strip().encode("cp1252") in pdf
    assert "Muster".encode() in pdf and b"@" not in pdf  # fictional, no addresses


def test_content_api_offers_hint_and_form(client):
    body = client.get(reverse("api-content")).json()["first_visit"]
    assert "Versichertenkarte" in body["hint"] and body["form"] is None

    setting = FirstVisit.load()
    setting.form_document = document()
    setting.save()
    form = client.get(reverse("api-content")).json()["first_visit"]["form"]
    assert form["label"] == "Anamnesebogen (PDF)"
    assert form["url"].startswith("/documents/") and form["url"].endswith(".pdf")
    assert form["size_kb"] >= 1
    download = client.get(form["url"])
    assert download.status_code == 200 and b"".join(download.streaming_content).startswith(b"%PDF")


def test_only_small_pdf_documents_are_accepted():
    setting = FirstVisit.load()
    setting.form_document = document("bogen.docx", b"not a pdf")
    with pytest.raises(ValidationError):
        setting.clean()
    setting.form_document = document("gross.pdf", b"%PDF" + b"0" * FORM_MAX_BYTES)
    with pytest.raises(ValidationError):
        setting.clean()
    setting.form_document = document()
    setting.clean()


def test_doctor_may_edit_first_visit_and_upload_documents():
    doctor = get_user_model().objects.create_user("aerztin@example.invalid", PASSWORD)
    doctor.groups.add(Group.objects.get(name=PRAXISLEITUNG))
    assert doctor.has_perm("cms.change_firstvisit")
    from wagtail.documents.permissions import permission_policy

    assert permission_policy.user_has_permission(doctor, "add")


def test_first_visit_flag_until_a_confirmed_visit_took_place(service):
    patient = website_patient()
    assert patient.first_visit is True
    start = local_dt(timezone.localdate() + timedelta(days=2), time(9, 0))
    appointment = booking.request_appointment(patient, service, start)
    booking.confirm(appointment, by=None)
    assert patient.first_visit is True  # upcoming, not attended yet
    Appointment.objects.filter(pk=appointment.pk).update(start=timezone.now() - timedelta(days=1))
    assert patient.first_visit is False

    known = patients.create_by_staff(
        by=None, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2)
    )
    assert known.first_visit is False


def test_me_reports_first_visit(client):
    patient = website_patient()
    client.force_login(patient.user)
    assert client.get(reverse("api-me")).json()["patient"]["first_visit"] is True


def test_confirmation_mail_repeats_hint_only_for_new_patients(service, mailoutbox, django_capture_on_commit_callbacks):
    setting = FirstVisit.load()
    setting.form_document = document()
    setting.save()
    new = website_patient()
    known = patients.create_by_staff(
        by=None, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2), email="erika@example.invalid"
    )
    start = local_dt(timezone.localdate() + timedelta(days=2), time(9, 0))
    with django_capture_on_commit_callbacks(execute=True):
        booking.confirm(booking.request_appointment(new, service, start), by=None)
        booking.book_by_staff(known, service, start + timedelta(hours=2), by=None)
    new_mail = next(m for m in mailoutbox if m.to == ["tom@example.invalid"] and "bestätigt" in m.subject)
    known_mail = next(m for m in mailoutbox if m.to == ["erika@example.invalid"])
    assert "Ihr erster Besuch bei uns" in new_mail.body and "#/patienteninformationen" in new_mail.body
    assert "Ihr erster Besuch" not in known_mail.body
