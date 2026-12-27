"""Admin help (F1 panel, handbook) and the setup checklist for a new practice. People are fictional."""

import json
from datetime import date, time

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import RequestFactory
from django.urls import reverse
from django_otp.plugins.otp_totp.models import TOTPDevice
from wagtail import hooks
from wagtail.admin.menu import help_menu
from wagtail.admin.viewsets import viewsets

from accounts.roles import EMPFANG, PRAXISLEITUNG
from cms.models import LegalPage, PracticeContact
from practice.admin_setup import setup_checklist
from practice.demo_website import seed_demo_website
from practice.models import Service, WeeklyWindow
from texts import admin_help
from texts.models import Text

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Passwort-2026!"
OUR_APPS = {"accounts", "appointments", "cms", "contact", "notifications", "patients", "practice", "texts"}


def staff(role, email):
    user = get_user_model().objects.create_user(email, PASSWORD)
    user.groups.add(Group.objects.get(name=role))
    return user


def catalog(language):
    return json.loads((settings.TEXT_CATALOG_DIR / f"{language}.json").read_text(encoding="utf-8"))


def our_admin_screens() -> list[str]:
    """URLs of the admin screens this project adds: its menu items and its viewsets."""
    urls = []
    for register in hooks.get_hooks("register_admin_menu_item"):
        if register.__module__.split(".")[0] in OUR_APPS:
            item = register()
            if item.url.startswith("/"):
                urls.append(item.url)
    for viewset in viewsets.viewsets:
        if type(viewset).__module__.split(".")[0] in OUR_APPS and getattr(viewset, "menu_url", None):
            urls.append(viewset.menu_url)
    urls += [reverse("appointments_calendar"), reverse("notifications_news"), reverse("login_report")]
    urls.append(reverse("appointments_statistics"))
    urls += [reverse("wagtailsettings:edit", args=["practice", "schedulesettings"]), reverse("admin_handbook")]
    return urls


def test_every_custom_admin_screen_has_help_topic():
    screens = our_admin_screens()
    assert len(screens) >= 12
    without_topic = [url for url in screens if admin_help.topic_for(url) == admin_help.GENERAL]
    assert without_topic == []
    assert admin_help.topic_for("/cms/appointments/?status=requested") == "requests"
    assert admin_help.topic_for("/cms/appointments/12/") != "requests"
    assert admin_help.topic_for("/cms/patients/?status=pending") == "registrations"
    assert admin_help.topic_for("/cms/no-such-page/") == admin_help.GENERAL

    topics = set(admin_help.ADMIN_HELP.values()) | set(admin_help.HANDBOOK)
    for language in ("en", "de"):
        texts = catalog(language)
        missing = [
            key
            for topic in sorted(topics)
            for key in (admin_help.title_key(topic), admin_help.body_key(topic))
            if not texts.get(key)
        ]
        assert missing == [], language


def test_help_panel_shows_topic_of_current_screen_without_markup(client):
    client.force_login(staff(EMPFANG, "empfang@example.invalid"))
    response = client.get(reverse("admin_help_topic"), {"path": "/cms/appointments/?status=requested"})
    assert response.status_code == 200
    html = response.content.decode()
    assert 'id="mp-help-title"' in html and "Terminanfragen" in html
    assert "<li>" in html and "<script" not in html

    home = client.get(reverse("wagtailadmin_home")).content.decode()
    assert "texts/admin-help.js" in home

    request = RequestFactory().get("/cms/")
    request.user = get_user_model().objects.get(email="empfang@example.invalid")
    names = [item.name for item in help_menu.menu_items_for_request(request)]
    assert "practice-handbook" in names and "editor-guide" not in names
    assert not any(name.startswith("whats-new-in-wagtail") for name in names)


def test_handbook_page_requires_admin_access(client):
    url = reverse("admin_handbook")
    assert client.get(url).status_code == 302  # to the admin login
    client.force_login(get_user_model().objects.create_user("patient@example.invalid", PASSWORD))
    assert client.get(url).status_code in (302, 403)
    assert client.get(reverse("admin_help_topic")).status_code in (302, 403)

    client.force_login(staff(EMPFANG, "empfang@example.invalid"))
    html = client.get(url).content.decode()
    assert 'href="#help-requests"' in html and 'id="help-erasure"' in html


def _set_up_practice():
    seed_demo_website()
    contact = PracticeContact.load()
    contact.address, contact.phone, contact.email = (
        "Musterweg 1, 12345 Musterstadt",
        "030 000000",
        "praxis@example.invalid",
    )
    contact.save()
    WeeklyWindow.objects.get_or_create(weekday=0, start=time(8), end=time(12))
    Service.objects.update_or_create(title="Sprechstunde", defaults={"is_active": True})
    for slug in LegalPage.Slug.values:
        LegalPage.objects.update_or_create(
            slug=slug,
            defaults={"title": "Geprüfte Seite", "intro": "Fertig.", "sections": [], "reviewed_at": date(2026, 12, 1)},
        )


def test_setup_checklist_reflects_state():
    WeeklyWindow.objects.all().delete()
    Service.objects.update(is_active=False)
    LegalPage.objects.update(reviewed_at=None)
    lead = staff(PRAXISLEITUNG, "dr.linden@example.invalid")
    state = {item.key: item.done for item in setup_checklist()}
    assert state == {
        "name": False,
        "website": False,
        "practice": state["practice"],
        "hours": False,
        "service": False,
        "legal": False,
        "reception": False,
        "two_factor": False,
    }

    _set_up_practice()
    reception = staff(EMPFANG, "empfang@example.invalid")
    for user in (lead, reception):
        TOTPDevice.objects.create(user=user, name="Authenticator-App", confirmed=True)
    items = setup_checklist()
    assert all(item.done for item in items), [item.key for item in items if not item.done]
    assert all(item.url.startswith("/cms/") and item.label for item in items)

    staff(EMPFANG, "neu@example.invalid")  # new colleague without two-factor login
    assert {item.key: item.done for item in setup_checklist()}["two_factor"] is False


def test_setup_panel_only_for_praxisleitung(client):
    WeeklyWindow.objects.all().delete()
    client.force_login(staff(EMPFANG, "empfang@example.invalid"))
    assert 'data-testid="setup-panel"' not in client.get(reverse("wagtailadmin_home")).content.decode()

    lead = staff(PRAXISLEITUNG, "dr.linden@example.invalid")
    client.force_login(lead)
    html = client.get(reverse("wagtailadmin_home")).content.decode()
    assert 'data-testid="setup-panel"' in html and "Sprechzeiten eintragen" in html

    _set_up_practice()
    for user in get_user_model().objects.all():
        TOTPDevice.objects.create(user=user, name="Authenticator-App", confirmed=True)
    assert 'data-testid="setup-panel"' not in client.get(reverse("wagtailadmin_home")).content.decode()


def test_helptext_escapes_markup_and_builds_lists():
    from texts.templatetags.texts import helptext

    html = helptext("Choose:\n- <b>Confirm</b>\n- Decline\n\n<script>alert(1)</script>")
    assert html == (
        "<p>Choose:</p><ul><li>&lt;b&gt;Confirm&lt;/b&gt;</li><li>Decline</li></ul>"
        "<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>"
    )


def test_setup_checklist_requires_practice_name(client):
    """The names shown on every page must be the practice's own, not the neutral default."""

    def done():
        return {item.key: item.done for item in setup_checklist()}["name"]

    assert Text.objects.get(key="brand.name", language="de").value == "Ihre Praxis"
    client.force_login(staff(PRAXISLEITUNG, "dr.linden@example.invalid"))
    url = next(item.url for item in setup_checklist() if item.key == "name")
    assert "brand.doctor_name" in client.get(url).content.decode()
    for key, value in (("brand.name", "Praxis Beispiel"), ("brand.doctor_name", "Dr. Erika Beispiel")):
        assert not done()
        text = Text.objects.get(key=key, language="de")
        assert client.post(reverse("texts:edit", args=[text.pk]), {"value": value}).status_code == 302
    assert done()


def test_demo_website_never_overwrites_edited_texts():
    Text.objects.filter(key="brand.name", language="de").update(value="Praxis Beispiel", edited_by_practice=True)
    seed_demo_website()
    assert Text.objects.get(key="brand.name", language="de").value == "Praxis Beispiel"
    assert Text.objects.get(key="brand.doctor_name", language="de").value == "Dr. Anna Linden"
