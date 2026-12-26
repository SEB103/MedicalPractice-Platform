"""Live notifications in the practice admin. All people are fictional."""

from datetime import date, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.staticfiles import finders
from django.urls import reverse
from django.utils import timezone
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG, PRAXISLEITUNG
from appointments import services as booking
from appointments.availability import local_dt
from patients import services as patients
from practice.models import Service, WeeklyWindow

pytestmark = pytest.mark.django_db
BIRTH = date(1980, 5, 17)
COUNTS = reverse("notifications_counts")
NEWS = reverse("notifications_news")


def staff(role, email):
    user = get_user_model().objects.create_user(email, "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def reception():
    return staff(EMPFANG, "empfang@example.invalid")


@pytest.fixture
def service():
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


@pytest.fixture
def day():
    candidate = timezone.localdate() + timedelta(days=3)
    return candidate + timedelta(days=(7 - candidate.weekday()) % 7)


def register(email="max@example.invalid", last_name="Mustermann"):
    return patients.register_from_website(
        email=email,
        password="Demo-Passwort-2026!",
        first_name="Max",
        last_name=last_name,
        birth_date=BIRTH,
    )


def approved(email="max@example.invalid", last_name="Mustermann"):
    return patients.approve(register(email, last_name), by=None)


def test_counts_require_staff_permission(client, reception):
    assert client.get(COUNTS).status_code == 302
    patient = approved()
    client.force_login(patient.user)
    assert client.get(COUNTS).status_code in (302, 403)
    client.force_login(reception)
    response = client.get(COUNTS)
    assert response.status_code == 200
    data = response.json()
    assert data["requests"] == 0 and data["registrations"] == 0  # Max is approved, no open work
    assert data["unseen"] == 1 and data["latest_kind"] == "Neue Registrierung"  # no names


def test_counts_reflect_open_work_and_events(client, reception, service, day):
    max_ = approved()
    first = booking.request_appointment(max_, service, local_dt(day, time(9)))
    second = booking.request_appointment(max_, service, local_dt(day, time(10)))
    booking.confirm(second, by=reception)
    booking.cancel_by_patient(second, max_)
    register("lena@example.invalid", "Probe")

    client.force_login(reception)
    data = client.get(COUNTS).json()
    assert data["requests"] == 1  # the confirmed (then cancelled) one is no open work
    assert data["registrations"] == 1
    assert data["unseen"] == 5  # two registrations, two requests, one patient cancellation
    assert data["latest_kind"] == "Neue Registrierung"
    assert ModelLogEntry.objects.filter(action="appointments.patient_cancel").count() == 1
    assert first.status == "requested"


def test_practice_cancellation_keeps_its_own_action(reception, service, day):
    appointment = booking.book_by_staff(approved(), service, local_dt(day, time(9)), by=reception)
    booking.cancel_by_practice(appointment, by=reception)
    actions = set(ModelLogEntry.objects.values_list("action", flat=True))
    assert "appointments.cancel" in actions and "appointments.patient_cancel" not in actions


def test_menu_labels_show_counts(client, reception, service, day):
    booking.request_appointment(approved(), service, local_dt(day, time(9)))
    register("lena@example.invalid", "Probe")
    client.force_login(reception)
    html = client.get(reverse("wagtailadmin_home")).content.decode()
    assert "Terminanfragen (1)" in html and "Patienten (1)" in html and "Neuigkeiten (3)" in html
    assert "admin-live.js" in html and 'rel="manifest"' in html


def test_news_lists_events_with_links_and_marks_seen(client, reception, service, day):
    max_ = approved()
    appointment = booking.request_appointment(max_, service, local_dt(day, time(9)))
    client.force_login(reception)
    html = client.get(NEWS).content.decode()
    assert "Terminanfrage" in html and "Mustermann, Max" in html
    assert reverse("appointments:inspect", args=[appointment.pk]) in html
    assert client.get(COUNTS).json()["unseen"] == 0


def test_news_survives_linked_registration(client, reception):
    existing = patients.create_by_staff(by=reception, first_name="Max", last_name="Mustermann", birth_date=BIRTH)
    patients.approve(existing, by=reception)
    patients.link_registration(register(), existing, by=reception)
    client.force_login(reception)
    response = client.get(NEWS)
    assert response.status_code == 200
    assert "Registrierung" in response.content.decode()


def test_news_hidden_without_permission(client):
    editor = get_user_model().objects.create_user("redaktion@example.invalid", "Demo-Passwort-2026!")
    editor.user_permissions.add(Permission.objects.get(codename="access_admin"))
    client.force_login(editor)
    assert client.get(NEWS).status_code in (302, 403)
    assert client.get(COUNTS).status_code in (302, 403)


def test_manifest_and_service_worker_are_public_and_cache_nothing(client):
    manifest = client.get("/cms-app/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest["Content-Type"].startswith("application/manifest+json")
    data = manifest.json()
    assert data["scope"] == "/cms/" and data["start_url"] == "/cms/" and data["display"] == "standalone"
    for icon in data["icons"]:
        assert finders.find(icon["src"].removeprefix("/static/"))

    worker = client.get("/cms-app/sw.js")
    assert worker.status_code == 200
    assert worker["Content-Type"].startswith("application/javascript")
    assert worker["Service-Worker-Allowed"] == "/cms/"
    body = worker.content.decode()
    assert "caches" not in body and "fetch" not in body


def test_praxisleitung_sees_news_too(client):
    doctor = staff(PRAXISLEITUNG, "dr.linden@example.invalid")
    client.force_login(doctor)
    assert client.get(NEWS).status_code == 200
