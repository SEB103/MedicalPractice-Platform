"""Guard and seed of the browser-test reset command. All data is fictional."""

from datetime import timedelta

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from appointments.availability import available_slots
from cms.models import FirstVisit
from practice.management.commands import e2e_reset
from patients.models import Patient
from practice.models import Service

pytestmark = pytest.mark.django_db


def test_e2e_reset_refuses_without_flag_or_on_other_database(monkeypatch):
    # Only the guard is exercised: never change settings.DATABASES in a test, because the test
    # runner drops the database named there when the session ends.
    monkeypatch.delenv("E2E", raising=False)
    with pytest.raises(CommandError, match="E2E=1"):
        e2e_reset.check_guard("medicalpractice_e2e")
    monkeypatch.setenv("E2E", "1")
    with pytest.raises(CommandError, match="_e2e"):
        e2e_reset.check_guard("medicalpractice_dev")
    assert e2e_reset.check_guard("medicalpractice_e2e") == "medicalpractice_e2e"


def test_e2e_reset_command_stops_before_dropping_anything(monkeypatch):
    dropped = []
    monkeypatch.setattr(e2e_reset, "recreate_database", dropped.append)
    monkeypatch.delenv("E2E", raising=False)
    with pytest.raises(CommandError):
        call_command("e2e_reset")
    assert dropped == []


def test_e2e_reset_seeds_bookable_practice():
    e2e_reset.seed_practice()
    service = Service.objects.get()
    assert available_slots(service, timezone.localdate() + timedelta(days=1))
    for email, *_ in e2e_reset.STAFF:
        user = authenticate(username=email, password=e2e_reset.STAFF_PASSWORD)
        assert user is not None and user.has_perm("wagtailadmin.access_admin")
    assert FirstVisit.load().form_document is not None
    jana, ben = (Patient.objects.get(user__email=email) for email, *_ in e2e_reset.PATIENTS)
    assert jana.appointments.filter(status="confirmed").count() == 1
    assert ben.status == "approved" and not ben.appointments.exists()
