"""Admin labels: English in code, German translation in locale/de (ADR 0006). People are fictional."""

import gettext
import re
from datetime import date
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from accounts.roles import EMPFANG
from patients import services as patients
from texts.management.commands.compile_translations import read_po

BACKEND = Path(settings.BASE_DIR)
PO = BACKEND / "locale" / "de" / "LC_MESSAGES" / "django.po"
APPS = ["accounts", "appointments", "cms", "notifications", "patients", "practice", "texts"]

PY_CALL = re.compile(r'(?<![\w.])_\(\s*((?:"(?:[^"\\\n]|\\.)*"\s*)+)\)')
PY_PIECE = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
TPL_TRANSLATE = re.compile(r'\{%\s*translate\s+"((?:[^"\\]|\\.)*)"\s*%\}|_\("((?:[^"\\]|\\.)*)"\)')
TPL_BLOCK = re.compile(r"\{%\s*blocktranslate\b[^%]*%\}(.*?)\{%\s*endblocktranslate\s*%\}", re.S)


def _unescape(text: str) -> str:
    return text.encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")


def used_msgids() -> set[str]:
    found: set[str] = set()
    for app in APPS:
        for path in (BACKEND / app).rglob("*.py"):
            if "migrations" in path.parts or "tests" in path.parts:
                continue
            source = path.read_text(encoding="utf-8")
            for call in PY_CALL.finditer(source):
                found.add("".join(_unescape(p) for p in PY_PIECE.findall(call.group(1))))
        for path in (BACKEND / app).rglob("*.html"):
            source = path.read_text(encoding="utf-8")
            for match in TPL_TRANSLATE.finditer(source):
                found.add(_unescape(match.group(1) or match.group(2)))
            for body in TPL_BLOCK.findall(source):
                body = re.sub(r"\{\{\s*(\w+)\s*\}\}", r"%(\1)s", body)
                found.add(" ".join(body.split()))
    return found


def test_no_untranslated_admin_strings():
    translations = read_po(PO)
    used = used_msgids()
    assert len(used) > 300
    missing = sorted(msgid for msgid in used if not translations.get(msgid))
    assert missing == []


def test_compiled_translations_match_po():
    """Run ``manage.py compile_translations`` after editing the .po file."""
    expected = {k: v for k, v in read_po(PO).items() if k and v}
    with open(PO.with_suffix(".mo"), "rb") as handle:
        compiled = gettext.GNUTranslations(handle)
    assert {k: compiled.gettext(k) for k in expected} == expected


@pytest.fixture
def reception(db):
    user = get_user_model().objects.create_user("empfang@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=EMPFANG))
    return user


def test_admin_german_by_default(client, reception):
    client.force_login(reception)
    html = client.get(reverse("appointments_calendar")).content.decode()
    assert "Nächste Woche" in html and "Kalender" in html
    assert "Next week" not in html


def test_admin_english_for_staff_preference(client, reception):
    from wagtail.users.models import UserProfile

    profile = UserProfile.get_for_user(reception)
    profile.preferred_language = "en"
    profile.save()
    client.force_login(reception)
    html = client.get(reverse("appointments_calendar")).content.decode()
    assert "Next week" in html and "Calendar" in html
    assert "Nächste Woche" not in html
    patients.create_by_staff(
        by=reception, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2)
    )
    html = client.get(reverse("patients:index")).content.decode()
    assert "Last name" in html and "Created by the practice" in html
    assert "Nachname" not in html
