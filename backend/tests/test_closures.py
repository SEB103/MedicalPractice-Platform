"""Closed days: a text for the website and a note only the practice sees."""

from datetime import timedelta
from importlib import import_module

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from accounts.roles import PRAXISLEITUNG
from practice.models import Closure

pytestmark = pytest.mark.django_db


def test_internal_note_not_in_public_schedule(client):
    day = timezone.localdate() + timedelta(days=3)
    Closure.objects.create(
        start_date=day, end_date=day, reason="Praxisurlaub", internal_note="Fortbildung Beispielstadt"
    )
    response = client.get("/api/v1/practice/schedule/")
    assert response.json()["closures"] == [{"start_date": f"{day}", "end_date": f"{day}", "reason": "Praxisurlaub"}]
    assert "Beispielstadt" not in response.content.decode()


def test_migration_moves_reason_to_internal_note():
    """Old notes were written without knowing that the website shows them."""
    day = timezone.localdate()
    old = Closure.objects.create(start_date=day, end_date=day, reason="Dr. Linden privat verhindert")
    empty = Closure.objects.create(start_date=day, end_date=day)
    migration = import_module("practice.migrations.0008_closure_internal_note")
    migration.move_reason_to_note(apps, None)
    old.refresh_from_db()
    empty.refresh_from_db()
    assert (old.reason, old.internal_note) == ("", "Dr. Linden privat verhindert")
    assert (empty.reason, empty.internal_note) == ("", "")
    migration.move_note_to_reason(apps, None)
    old.refresh_from_db()
    assert old.reason == "Dr. Linden privat verhindert"


def test_admin_form_explains_who_sees_which_text(client):
    lead = get_user_model().objects.create_user("lead@example.invalid", "Demo-Passwort-2026!")
    lead.groups.add(Group.objects.get(name=PRAXISLEITUNG))
    client.force_login(lead)
    html = client.get(reverse("closure:add")).content.decode()
    assert "Text für die Website" in html and "Interne Notiz" in html
    day = timezone.localdate() + timedelta(days=5)
    form = {"start_date": f"{day}", "end_date": f"{day}", "reason": "", "internal_note": "Fortbildung"}
    assert client.post(reverse("closure:add"), form).status_code == 302
    assert Closure.objects.get().internal_note == "Fortbildung"
    assert "Fortbildung" in client.get(reverse("closure:index")).content.decode()
