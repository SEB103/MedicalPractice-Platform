"""Reminders need the patient's express consent, with proof of when and by whom it was given
(Art. 7 DSGVO; DSK position paper of 16 June 2025). All people and addresses are fictional."""

import importlib
from datetime import date, time, timedelta

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import local_dt
from notifications.reminders import send_due_reminders
from patients import invitations, services
from patients.export import patient_data
from patients.models import Patient
from practice.models import Service

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
MONDAY = date(2027, 3, 29)
REGISTRATION = {
    "email": "max@example.invalid",
    "password": PASSWORD,
    "first_name": "Max",
    "last_name": "Mustermann",
    "birth_date": "1980-05-17",
    "privacy_accepted": True,
}


@pytest.fixture(autouse=True)
def _no_throttle_state():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def reception():
    user = get_user_model().objects.create_user("empfang@example.invalid", PASSWORD)
    user.groups.add(Group.objects.get(name=EMPFANG))
    return user


def register(**extra):
    data = {k: v for k, v in REGISTRATION.items() if k != "privacy_accepted"}
    return services.register_from_website(**data | {"birth_date": date(1980, 5, 17)}, **extra)


def by_staff(by, **extra):
    data = {"first_name": "Erika", "last_name": "Musterfrau", "birth_date": date(1975, 1, 2)}
    return services.create_by_staff(by=by, email="erika@example.invalid", **data, **extra)


def actions(patient):
    entries = ModelLogEntry.objects.filter(object_id=str(patient.pk), action__startswith="patients.reminders")
    return list(entries.order_by("pk").values_list("action", "user"))


def api(user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    return client


@pytest.mark.parametrize("extra, given", [({}, False), ({"reminders_consent": True}, True)])
def test_registration_asks_for_consent(extra, given):
    assert api().post(reverse("api-register"), {**REGISTRATION, **extra}, format="json").status_code == 202
    patient = Patient.objects.get()
    assert patient.reminders_enabled is given
    assert (patient.reminders_consent_at is not None) is given
    assert actions(patient) == ([("patients.reminders_consent", patient.user_id)] if given else [])


def test_patient_gives_and_withdraws_consent_in_the_settings():
    patient = register()
    client = api(patient.user)

    def switch(value):
        response = client.patch(reverse("api-me"), {"reminders_enabled": value}, format="json")
        assert response.status_code == 200 and response.json()["patient"]["reminders_enabled"] is value
        patient.refresh_from_db()
        return patient.reminders_consent_at

    given = switch(True)
    assert given is not None
    assert switch(True) == given  # the first moment stays the proof
    client.patch(reverse("api-me"), {"phone": "+49 30 23125 000"}, format="json")
    patient.refresh_from_db()
    assert patient.reminders_consent_at == given and patient.phone
    assert switch(False) is None
    assert actions(patient) == [
        ("patients.reminders_consent", patient.user_id),
        ("patients.reminders_withdrawn", patient.user_id),
    ]


@pytest.mark.parametrize("ticked", [False, True])
def test_invitation_asks_for_consent_and_keeps_one_already_given(reception, ticked):
    erika = by_staff(reception)
    invitations.send_invitation(erika, by=reception)
    data = {"token": invitations.invitation_token(erika), "password": PASSWORD, "privacy_accepted": True}
    if ticked:
        data["reminders_consent"] = True
    assert api().post(reverse("api-invitation-accept"), data, format="json").status_code == 200
    erika.refresh_from_db()
    assert erika.reminders_enabled is ticked

    paper = services.create_by_staff(
        by=reception, first_name="Eva", last_name="Probe", birth_date=date(1970, 2, 3),
        email="eva@example.invalid", reminders_enabled=True,
    )  # fmt: skip
    given = paper.reminders_consent_at
    invitations.send_invitation(paper, by=reception)
    data = {"token": invitations.invitation_token(paper), "password": PASSWORD, "privacy_accepted": True}
    assert api().post(reverse("api-invitation-accept"), data, format="json").status_code == 200
    paper.refresh_from_db()
    assert paper.reminders_enabled and paper.reminders_consent_at == given


def test_practice_records_and_removes_consent(client, reception):
    client.force_login(reception)
    page = client.get(reverse("patients:add"))
    assert page.context["form"]["reminders_enabled"].value() is False  # never ticked in advance
    form = {
        "first_name": "Erika",
        "last_name": "Musterfrau",
        "birth_date": "1975-01-02",
        "email": "erika@example.invalid",
    }
    client.post(reverse("patients:add"), {**form, "reminders_enabled": "on"})
    erika = Patient.objects.get()
    assert erika.reminders_enabled and erika.reminders_consent_at is not None
    record = client.get(reverse("patients:inspect", args=[erika.pk])).content.decode()
    assert "Einwilligung in Erinnerungen am" in record

    edit = reverse("patients:edit", args=[erika.pk])
    given = erika.reminders_consent_at
    client.post(edit, {**form, "phone": "+49 30 23125 000", "reminders_enabled": "on"})
    erika.refresh_from_db()
    assert erika.phone and erika.reminders_consent_at == given
    client.post(edit, form)
    erika.refresh_from_db()
    assert not erika.reminders_enabled and erika.reminders_consent_at is None
    assert actions(erika) == [
        ("patients.reminders_consent_staff", reception.pk),
        ("patients.reminders_withdrawn", reception.pk),
    ]


def test_linking_an_account_keeps_the_patients_consent(reception):
    target = by_staff(reception)
    registration = register(reminders_consent=True)
    given = registration.reminders_consent_at
    linked = services.link_registration(registration, target, by=reception)
    linked.refresh_from_db()
    assert linked.reminders_enabled and linked.reminders_consent_at == given
    assert actions(linked) == [("patients.reminders_consent", linked.user_id)]


def test_no_reminder_without_proof_of_consent(reception, mailoutbox):
    service = Service.objects.create(title="Beratung", duration_minutes=30)
    erika = by_staff(reception)
    booking.book_by_staff(erika, service, local_dt(MONDAY, time(9)), by=reception)
    day_before = local_dt(MONDAY - timedelta(days=1), time(10))
    Patient.objects.update(reminders_enabled=True)  # switched on, but nobody knows since when
    assert send_due_reminders(day_before).due == 0
    services.set_reminders(Patient.objects.get(), False, by=reception)
    services.set_reminders(Patient.objects.get(), True, by=reception)
    mailoutbox.clear()
    assert send_due_reminders(day_before).sent == 1
    assert "keine Erinnerungen mehr" in mailoutbox[0].body and "Bescheid" in mailoutbox[0].body


def test_reminder_tells_account_holders_where_to_switch_it_off(mailoutbox):
    service = Service.objects.create(title="Beratung", duration_minutes=30)
    patient = register(reminders_consent=True)
    patient.user.email_verified_at = timezone.now()
    patient.user.save()
    services.approve(patient, by=None)
    booking.book_by_staff(patient, service, local_dt(MONDAY, time(9)), by=None)
    mailoutbox.clear()
    assert send_due_reminders(local_dt(MONDAY - timedelta(days=1), time(10))).sent == 1
    assert "/patient/settings" in mailoutbox[0].body


def test_migration_switches_off_reminders_nobody_consented_to(reception):
    agreed = by_staff(reception, reminders_enabled=True)
    unasked = register()
    Patient.objects.filter(pk=unasked.pk).update(reminders_enabled=True)  # the old default
    importlib.import_module("patients.migrations.0008_reminders_consent").switch_off(apps, None)
    agreed.refresh_from_db()
    unasked.refresh_from_db()
    assert agreed.reminders_enabled and not unasked.reminders_enabled


def test_data_export_names_the_moment_of_consent():
    rows = {row["feld"]: row["wert"] for row in patient_data(register(reminders_consent=True))["verwaltung"]}
    assert rows["Einwilligung in Erinnerungen am"]
