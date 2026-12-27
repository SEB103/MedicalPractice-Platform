"""Mailbox of the practice, entered in the admin (ADR 0008). All addresses are fictional."""

import re

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.mail import send_mail
from django.core.mail.backends.smtp import EmailBackend as SmtpBackend
from django.urls import reverse

from accounts.roles import EMPFANG, PRAXISLEITUNG
from notifications.models import MessageSettings

pytestmark = pytest.mark.django_db
SECRET = "abcd-efgh-ijkl-mnop"
FORM = {
    "provider": "google",
    "from_address": "termine@praxis-beispiel.example",
    "username": "",
    "new_password": SECRET,
    "host": "",
    "security": "starttls",
    "decision_emails": "on",
    "waitlist_emails": "on",
    "reminder_emails": "on",
}


@pytest.fixture
def url():
    return reverse("wagtailsettings:edit", args=["notifications", "messagesettings", MessageSettings.load().pk])


def staff(role):
    user = get_user_model().objects.create_user(f"{role.lower()}@example.invalid", "Demo-Passwort-2026!")
    user.groups.add(Group.objects.get(name=role))
    return user


@pytest.fixture
def lead(client):
    client.force_login(staff(PRAXISLEITUNG))
    return client


def saved(client, url, **changes):
    """Post the form; returns the page text if it was refused, else ``None``."""
    response = client.post(url, {**FORM, **changes})
    if response.status_code == 302:
        return None
    return response.content.decode()


@pytest.fixture
def smtp(monkeypatch, settings):
    """Record what would go to a real mail server."""
    settings.EMAIL_BACKEND = "notifications.mail.PracticeEmailBackend"
    settings.SERVER_EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    sent = []

    def send_messages(self, messages):
        sent.extend((self, message) for message in messages)
        return len(messages)

    monkeypatch.setattr(SmtpBackend, "send_messages", send_messages)
    return sent


def test_only_the_practice_lead_may_change_it(client, url):
    client.force_login(staff(EMPFANG))
    assert client.get(url).status_code == 302
    client.force_login(staff(PRAXISLEITUNG))
    assert client.get(url).status_code == 200


def test_password_is_encrypted_and_never_shown(lead, url):
    assert saved(lead, url) is None
    stored = MessageSettings.load()
    assert SECRET not in stored.password_encrypted and stored.password() == SECRET
    page = lead.get(url).content.decode()
    assert SECRET not in page and stored.password_encrypted not in page
    assert saved(lead, url, new_password="", waitlist_emails="") is None  # empty = keep it
    assert MessageSettings.load().password() == SECRET


@pytest.mark.parametrize(
    "provider, extra, expected",
    [
        ("google", {}, ("smtp.gmail.com", 587, True, False)),
        ("microsoft", {}, ("smtp.office365.com", 587, True, False)),
        ("other", {"host": "smtp.anbieter.example", "security": "ssl"}, ("smtp.anbieter.example", 465, False, True)),
    ],
)
def test_all_mail_goes_through_the_mailbox_of_the_practice(lead, url, smtp, settings, provider, extra, expected):
    settings.PRACTICE_NAME = "Praxis Beispiel"
    assert saved(lead, url, provider=provider, **extra) is None
    send_mail("Betreff", "Text", None, ["max@example.invalid"])
    [(backend, message)] = smtp
    assert (backend.host, backend.port, backend.use_tls, backend.use_ssl) == expected
    assert (backend.username, backend.password) == (FORM["from_address"], SECRET)
    assert message.from_email == "Praxis Beispiel <termine@praxis-beispiel.example>"
    assert mail.outbox == []


def test_without_an_entry_the_server_settings_stay_in_use(smtp, settings):
    send_mail("Betreff", "Text", None, ["max@example.invalid"])
    assert smtp == [] and mail.outbox[0].from_email == settings.DEFAULT_FROM_EMAIL


def test_unreadable_password_fails_instead_of_using_another_sender(lead, url, smtp, settings):
    saved(lead, url)
    settings.SECRET_KEY = "another-key-" * 5
    with pytest.raises(Exception, match="password"):
        send_mail("Betreff", "Text", None, ["max@example.invalid"])
    assert smtp == [] and mail.outbox == []


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"from_address": ""}, "from_address"),
        ({"new_password": ""}, "new_password"),
        ({"provider": "other", "host": ""}, "host"),
        ({"provider": "other", "host": "localhost"}, "host"),
        ({"provider": "other", "host": "postgres"}, "host"),
        ({"provider": "other", "host": "127.0.0.1"}, "host"),
    ],
)
def test_incomplete_or_internal_servers_are_refused(lead, url, changes, field):
    page = saved(lead, url, **changes)
    assert page is not None and re.search(rf'id="[^"]*{field}[^"]*error', page)
    assert MessageSettings.load().provider == "server"


def test_another_server_needs_the_password_again(lead, url):
    """Otherwise a stolen staff session could send the stored password to a server of its own."""
    saved(lead, url)
    other = {"provider": "other", "host": "smtp.anbieter.example", "new_password": ""}
    assert saved(lead, url, **other) is not None
    assert MessageSettings.load().provider == "google"


def test_save_and_send_a_test_mail(lead, url, smtp):
    page = lead.post(url, {**FORM, "send_test": "1"}, follow=True).content.decode()
    [(_backend, message)] = smtp
    assert message.to == ["praxisleitung@example.invalid"] and SECRET not in message.body
    assert "praxisleitung@example.invalid" in page


def test_failed_test_mail_says_what_to_check_without_details(lead, url, smtp, monkeypatch):
    import smtplib

    def refuse(self, messages):
        raise smtplib.SMTPAuthenticationError(535, b"secret server answer")

    monkeypatch.setattr(SmtpBackend, "send_messages", refuse)
    page = lead.post(url, {**FORM, "send_test": "1"}, follow=True).content.decode()
    assert "hat Benutzername oder Passwort abgelehnt" in page and "secret server answer" not in page


def test_warns_about_a_personal_mailbox(lead, url):
    page = lead.post(url, {**FORM, "from_address": "praxis.beispiel@gmail.com"}, follow=True).content.decode()
    assert "Auftragsverarbeitung" in page
