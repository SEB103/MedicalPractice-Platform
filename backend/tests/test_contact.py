"""Contact form of the website and "Messages" in the admin. All people and addresses are fictional."""

import logging
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from wagtail.models import ModelLogEntry

from accounts.roles import EMPFANG, PRAXISLEITUNG
from cms.models import LegalPage, PracticeContact
from contact import services
from contact.models import ContactMessage, ContactSettings

pytestmark = pytest.mark.django_db
URL = reverse("api-contact")
SECRET = "Geheimtext-4711"
VALID = {
    "name": "Erika Musterfrau",
    "email": "erika@example.invalid",
    "topic": "organisation",
    "message": f"Haben Sie Parkplätze? {SECRET}",
}


@pytest.fixture(autouse=True)
def _no_throttle_state():
    cache.clear()


@pytest.fixture
def form():
    practice = PracticeContact.load()
    practice.email = "praxis@example.invalid"
    practice.save()
    settings = ContactSettings.load()
    settings.enabled = True
    settings.save()
    return settings


def send(**changes):
    return APIClient().post(URL, {**VALID, **changes}, format="json")


def stored(**changes):
    return ContactMessage.objects.create(**{**VALID, **changes})


def staff(role):
    user = get_user_model().objects.create_user(f"{role.lower()}@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=role))
    return user


def action(message, name):
    return reverse("contact_message_action", args=[message.pk, name])


def test_message_is_stored(form):
    response = send(phone=" 01234 567890 ")
    assert response.status_code == 202
    assert response.json() == {"detail": "message_received"}  # nothing about the stored record
    message = ContactMessage.objects.get()
    assert (message.name, message.email, message.phone) == (VALID["name"], VALID["email"], "01234 567890")
    assert message.handled_at is None


def test_message_text_not_in_mail_or_log(form, django_capture_on_commit_callbacks, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    with django_capture_on_commit_callbacks(execute=True):
        assert send().status_code == 202
    assert [m.to for m in mail.outbox] == [["praxis@example.invalid"]]
    sent = mail.outbox[0].subject + mail.outbox[0].body
    assert "/cms/messages/" in sent
    private = (SECRET, "Erika", "Musterfrau", "erika@")
    assert not [word for word in private if word in sent]

    def refuse(*args, **kwargs):
        raise OSError(f"refused {VALID['email']} {SECRET}")

    monkeypatch.setattr("contact.services.send_mail", refuse)
    with django_capture_on_commit_callbacks(execute=True):
        assert send().status_code == 202  # stored and shown in the admin, also without the e-mail
    assert ContactMessage.objects.count() == 2
    assert "OSError" in caplog.text
    assert not [word for word in private if word in caplog.text]
    log = " ".join(f"{e.label} {e.data}" for e in ModelLogEntry.objects.filter(action__startswith="contact."))
    assert log and not [word for word in private if word in log]


def test_no_mail_without_practice_address(form, django_capture_on_commit_callbacks):
    PracticeContact.objects.update(email="")
    with django_capture_on_commit_callbacks(execute=True):
        assert send().status_code == 202
    assert mail.outbox == []


def test_honeypot_accepted_but_not_stored(form, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        response = send(website="https://spam.example.invalid")
    assert response.status_code == 202 and response.json() == {"detail": "message_received"}
    assert not ContactMessage.objects.exists() and mail.outbox == []


def test_throttle(form):
    for _attempt in range(3):
        assert send(message="").status_code == 400  # correcting a typing error costs nothing
    for _attempt in range(5):
        assert send().status_code == 202
    response = send()
    assert response.status_code == 429
    assert response.json()["code"] == "too_many_messages"
    assert ContactMessage.objects.count() == 5


def test_disabled_form_is_404_and_hidden(client):
    assert ContactSettings.load().enabled is False  # the default
    assert send().status_code == 404
    assert client.get(reverse("api-content")).json()["contact"]["form_enabled"] is False
    client.force_login(staff(EMPFANG))
    messages_link = f'"{reverse("messages:index")}"'
    assert messages_link not in client.get(reverse("wagtailadmin_home")).content.decode()
    stored()  # switched off later: open messages stay reachable
    assert messages_link in client.get(reverse("wagtailadmin_home")).content.decode()


def test_enabled_form_is_announced(client, form):
    assert client.get(reverse("api-content")).json()["contact"]["form_enabled"] is True


def test_csrf_is_required(form):
    assert APIClient(enforce_csrf_checks=True).post(URL, VALID, format="json").status_code == 403


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"name": " "}, "name"),
        ({"message": ""}, "message"),
        ({"message": "x" * 2001}, "message"),
        ({"email": ""}, "email"),  # neither e-mail nor phone: no way to answer
        ({"email": "keine-adresse"}, "email"),
        ({"topic": "other-topic"}, "topic"),
        ({"topic": "prescription"}, "phone"),  # the practice calls back
    ],
)
def test_validation(form, changes, field):
    response = send(**changes)
    assert response.status_code == 400
    assert list(response.json()["fields"]) == [field]
    assert not ContactMessage.objects.exists()


def test_callback_needs_only_name_and_phone(form):
    assert send(topic="prescription", phone="01234 567890", email="", message="").status_code == 202


def test_enabling_needs_a_reviewed_privacy_policy():
    page = LegalPage.objects.get(slug="datenschutz")
    settings = ContactSettings.load()
    settings.enabled = True
    with pytest.raises(ValidationError):  # not reviewed
        settings.full_clean()
    page.reviewed_at = timezone.localdate()
    page.save()
    settings.full_clean()
    page.sections = [("section", {"heading": "Stand", "text": "Stand: heute"})]
    page.save()
    with pytest.raises(ValidationError):  # an older page that does not mention the form
        settings.full_clean()
    settings.enabled = False
    settings.full_clean()


def test_purge_after_retention(form):
    now = timezone.now()
    old = stored(handled_at=now - timedelta(days=91), created_at=now - timedelta(days=120))
    recent = stored(handled_at=now - timedelta(days=89), created_at=now - timedelta(days=200))
    waiting = stored(created_at=now - timedelta(days=400))  # nobody has dealt with it yet
    call_command("purge_contact_messages")
    assert set(ContactMessage.objects.values_list("pk", flat=True)) == {recent.pk, waiting.pk}
    form.retention_days = 30
    form.save()
    assert services.purge() == 1
    assert old.pk != recent.pk and ContactMessage.objects.get() == waiting


def test_html_is_escaped_in_admin(client, form):
    evil = '<script>alert("x")</script>'
    message = services.receive(
        name=evil, email="e@example.invalid", phone="", topic="other", message=evil + "\nZeile 2"
    )
    client.force_login(staff(EMPFANG))
    for url in (
        reverse("messages:index"),
        reverse("messages:inspect", args=[message.pk]),
        reverse("notifications_news"),
    ):
        html = client.get(url).content.decode()
        assert "&lt;script&gt;alert(" in html
        assert evil not in html


def test_reception_marks_as_done_and_back(client, form):
    first, second = stored(), stored(name="Max Mustermann")
    reception = staff(EMPFANG)
    client.force_login(reception)
    counts = reverse("notifications_counts")
    assert client.get(counts).json()["messages"] == 2
    assert "Nachrichten (2)" in client.get(reverse("wagtailadmin_home")).content.decode()
    page = client.get(reverse("messages:inspect", args=[first.pk])).content.decode()
    assert SECRET in page and "mailto:erika@example.invalid" in page

    assert client.get(action(first, "done")).status_code == 405
    client.post(action(first, "done"))
    first.refresh_from_db()
    assert first.handled_by == reception and first.handled_at
    assert client.get(counts).json()["messages"] == 1

    done_at = first.handled_at
    services.mark_done(first, by=None)  # a second click changes nothing
    first.refresh_from_db()
    assert (first.handled_at, first.handled_by) == (done_at, reception)
    client.post(action(first, "reopen"))
    first.refresh_from_db()
    assert first.handled_at is None and first.handled_by is None
    assert second.handled_at is None


def test_open_messages_are_listed_first(client, form):
    now = timezone.now()
    stored(name="Alte Offene", created_at=now - timedelta(days=5))
    stored(name="Neue Erledigte", handled_at=now)
    stored(name="Neue Offene")
    client.force_login(staff(EMPFANG))
    listing = client.get(reverse("messages:index")).content.decode()
    assert listing.index("Neue Offene") < listing.index("Alte Offene") < listing.index("Neue Erledigte")


def test_news_lists_the_message(client, form):
    message = services.receive(**VALID, phone="")
    client.force_login(staff(EMPFANG))
    assert client.get(reverse("notifications_counts")).json()["latest_kind"] == "Neue Nachricht"
    html = client.get(reverse("notifications_news")).content.decode()
    assert reverse("messages:inspect", args=[message.pk]) in html and SECRET not in html
    message.delete()
    assert client.get(reverse("notifications_news")).status_code == 200


def test_permissions(client, form):
    message = stored()
    client.force_login(staff(EMPFANG))
    delete = reverse("messages:delete", args=[message.pk])
    assert client.post(delete).status_code == 302 and ContactMessage.objects.exists()  # no permission
    assert client.get(reverse("messages:add")).status_code == 302
    assert client.get(reverse("messages:edit", args=[message.pk])).status_code == 302
    settings_url = reverse("wagtailsettings:edit", args=["contact", "contactsettings"])
    assert client.get(settings_url).status_code == 302

    editor = get_user_model().objects.create_user("redaktion@example.invalid", "Demo-Passwort-2026!")
    editor.user_permissions.add(*Group.objects.get(name=EMPFANG).permissions.filter(codename="access_admin"))
    client.force_login(editor)
    client.post(action(message, "done"))
    message.refresh_from_db()
    assert message.handled_at is None
    assert client.get(reverse("messages:inspect", args=[message.pk])).status_code == 302

    client.force_login(staff(PRAXISLEITUNG))
    assert client.get(settings_url, follow=True).status_code == 200
    client.post(delete)
    assert not ContactMessage.objects.exists()
    assert not ModelLogEntry.objects.filter(label__contains="Erika").exists()


def test_superuser_cannot_write_or_change_messages(client, form):
    message = stored()
    client.force_login(get_user_model().objects.create_superuser("technik@example.invalid", "Demo-Passwort-2026!"))
    assert client.get(reverse("messages:index")).status_code == 200
    assert client.get(reverse("messages:edit", args=[message.pk])).status_code == 302
