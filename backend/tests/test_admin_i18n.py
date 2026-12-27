"""Admin labels: English in code, German translation in locale/de (ADR 0006). People are fictional."""

import gettext
import re
from datetime import date, time, timedelta
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from accounts.roles import EMPFANG
from appointments import services as booking
from appointments.availability import local_dt
from patients import services as patients
from practice.models import Closure, Service, WeeklyWindow
from texts.management.commands.compile_translations import read_po

BACKEND = Path(settings.BASE_DIR)
PO = BACKEND / "locale" / "de" / "LC_MESSAGES" / "django.po"
APPS = [
    "accounts",
    "appointments",
    "cms",
    "contact",
    "notifications",
    "operations",
    "patients",
    "practice",
    "texts",
    "waitlist",
]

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
    patients.create_by_staff(by=reception, first_name="Erika", last_name="Musterfrau", birth_date=date(1975, 1, 2))
    html = client.get(reverse("patients:index")).content.decode()
    assert "Last name" in html and "Created by the practice" in html
    assert "Nachname" not in html


GERMAN = re.compile(
    r"[äöüß]|\b(Anfrage|Geschlossen|frei|Zeit blockiert|Verwaltung|Termine?|Uhr|Heute|Hinweis|Notiz|Praxisleitung)\b"
)


def test_english_admin_has_no_german_calendar_labels(client, reception):
    """Calendar, lists and title in English; only names and texts typed by the practice stay as they are."""
    from wagtail.users.models import UserProfile

    UserProfile.objects.update_or_create(user=reception, defaults={"preferred_language": "en"})
    service = Service.objects.create(title="Consultation", duration_minutes=30)
    monday = timezone.localdate() + timedelta(days=14 - timezone.localdate().weekday())
    for weekday in range(5):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    person = patients.register_from_website(
        email="max@example.invalid",
        password="Demo-Passwort-2026!",
        first_name="Max",
        last_name="Mustermann",
        birth_date=date(1980, 5, 17),
    )
    booking.request_appointment(patients.approve(person, by=None), service, local_dt(monday, time(9)))
    booking.block_time(local_dt(monday, time(10)), local_dt(monday, time(11)), by=reception)
    Closure.objects.create(start_date=monday + timedelta(days=1), end_date=monday + timedelta(days=1))
    client.force_login(reception)

    def visible(url):
        html = client.get(url).content.decode()
        html = re.sub(r"(?s)<(script|style|template)\b.*?</\1>|<!--.*?-->", " ", html)
        labels = " ".join(re.findall(r'(?:title|aria-label|placeholder)="([^"]*)"', html))
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html) + labels)

    calendar = visible(f"{reverse('appointments_calendar')}?week={monday.isoformat()}")
    for label in ("Request · Mustermann, Max", "Time blocked", "free", "Closed"):
        assert label in calendar
    urls = [
        f"{reverse('appointments_calendar')}?week={monday.isoformat()}",
        reverse("appointments:index"),
        reverse("wagtailadmin_home"),
        reverse("closure:index"),
        reverse("closure:add"),
        reverse("appointments_day_list", args=[monday.isoformat()]),
    ]
    found = {url: GERMAN.search(visible(url)) for url in urls}
    assert {url: hit.group() for url, hit in found.items() if hit} == {}
    assert "· Administration" in visible(reverse("wagtailadmin_home"))
