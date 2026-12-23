"""Interface texts: catalog sync, lookup with fallback, public API, admin editor."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from accounts.roles import EMPFANG, PRAXISLEITUNG
from texts import catalog
from texts.catalog import placeholders, sync, t
from texts.models import Text

pytestmark = pytest.mark.django_db


@pytest.fixture
def catalog_dir(tmp_path, settings):
    def write(en, de):
        (tmp_path / "en.json").write_text(json.dumps(en), encoding="utf-8")
        (tmp_path / "de.json").write_text(json.dumps(de), encoding="utf-8")
        sync()

    settings.TEXT_CATALOG_DIR = tmp_path
    Text.objects.all().delete()
    catalog._cache.clear()
    return write


def test_sync_adds_missing_keys_and_reports_obsolete(catalog_dir):
    catalog_dir({"a.hello": "Hello", "a.only_en": "Only English"}, {"a.hello": "Hallo"})
    assert Text.objects.count() == 3
    assert Text.objects.get(key="a.hello", language="de").section == "a"
    catalog_dir({"a.hello": "Hello"}, {"a.hello": "Hallo"})
    assert sync()["obsolete"] == ["a.only_en"]
    assert Text.objects.filter(key="a.only_en").exists()


def test_sync_does_not_overwrite_practice_edits(catalog_dir):
    catalog_dir({"a.x": "One", "a.y": "Two"}, {"a.x": "Eins", "a.y": "Zwei"})
    Text.objects.filter(key="a.x", language="de").update(value="Praxis-Text", edited_by_practice=True)
    catalog_dir({"a.x": "One!", "a.y": "Two!"}, {"a.x": "Eins!", "a.y": "Zwei!"})
    assert Text.objects.get(key="a.x", language="de").value == "Praxis-Text"
    assert Text.objects.get(key="a.y", language="de").value == "Zwei!"


def test_t_falls_back_to_english_then_key(catalog_dir):
    catalog_dir({"a.greet": "Hello {name}", "a.en": "English only"}, {"a.greet": "Hallo {name}"})
    assert t("a.greet", "de", name="Erika") == "Hallo Erika"
    assert t("a.en", "de") == "English only"
    assert t("a.missing", "de") == "a.missing"
    assert t("a.greet", "en") == "Hello {name}"  # unknown placeholders stay visible, never crash


def test_texts_api_public_with_etag_and_304(client, catalog_dir):
    catalog_dir({"a.x": "One", "a.y": "Two"}, {"a.x": "Eins"})
    response = client.get(reverse("api-texts"))
    data = response.json()
    assert response.status_code == 200 and data["language"] == "de"
    assert data["texts"] == {"a.x": "Eins", "a.y": "Two"}
    assert "max-age=300" in response["Cache-Control"]
    again = client.get(reverse("api-texts"), HTTP_IF_NONE_MATCH=response["ETag"])
    assert again.status_code == 304
    english = client.get(reverse("api-texts"), {"lang": "en"})
    assert english.json()["texts"]["a.x"] == "One" and english["ETag"] != response["ETag"]


def test_unsupported_language_400(client):
    response = client.get(reverse("api-texts"), {"lang": "fr"})
    assert response.status_code == 400 and response.json()["code"] == "unsupported_language"


def test_etag_changes_after_edit(client, catalog_dir):
    catalog_dir({"a.x": "One"}, {"a.x": "Eins"})
    first = client.get(reverse("api-texts"))["ETag"]
    text = Text.objects.get(key="a.x", language="de")
    text.value = "Neu"
    text.save()
    second = client.get(reverse("api-texts"))
    assert second["ETag"] != first and second.json()["texts"]["a.x"] == "Neu"


def staff(role):
    user = get_user_model().objects.create_user(f"{role.lower()}@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=role))
    return user


def test_placeholder_mismatch_rejected_and_edit_marked(client, catalog_dir):
    catalog_dir({"a.greet": "Hello {name}"}, {"a.greet": "Hallo {name}"})
    client.force_login(staff(PRAXISLEITUNG))
    text = Text.objects.get(key="a.greet", language="de")
    url = reverse("texts:edit", args=[text.pk])
    response = client.post(url, {"value": "Guten Tag"})
    assert response.status_code == 200 and "Platzhalter" in response.content.decode()
    client.post(url, {"value": "Guten Tag, {name}"})
    text.refresh_from_db()
    assert text.value == "Guten Tag, {name}" and text.edited_by_practice


def test_untranslated_filter(client, catalog_dir):
    catalog_dir({"a.x": "One", "a.y": "Two"}, {"a.x": "Eins"})
    client.force_login(staff(PRAXISLEITUNG))
    html = client.get(reverse("texts:index"), {"untranslated": "on"}).content.decode()
    assert "a.y" in html and "a.x" not in html


def test_empfang_cannot_edit_texts(client, catalog_dir):
    catalog_dir({"a.x": "One"}, {"a.x": "Eins"})
    client.force_login(staff(EMPFANG))
    text = Text.objects.get(key="a.x", language="de")
    assert client.get(reverse("texts:index")).status_code == 302
    client.post(reverse("texts:edit", args=[text.pk]), {"value": "Hack"})
    text.refresh_from_db()
    assert text.value == "Eins"


def test_placeholders():
    assert placeholders("Am {date} um {time} ({date})") == {"date", "time"}
