"""Receive, finish and delete messages of the contact form.

The e-mail to the practice only says that there is a message; its content stays in the admin.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from wagtail.log_actions import log

from cms.models import PracticeContact
from operations.jobs import MAIL, record_mail_error, record_success
from texts.catalog import t

from .models import ContactMessage, ContactSettings

logger = logging.getLogger(__name__)


def receive(*, name: str, email: str, phone: str, topic: str, message: str) -> ContactMessage:
    with transaction.atomic():
        saved = ContactMessage.objects.create(name=name, email=email, phone=phone, topic=topic, message=message)
        log(instance=saved, action="contact.received", title=str(saved))
        transaction.on_commit(_tell_practice)
    return saved


def _tell_practice() -> None:
    address = PracticeContact.load().email
    if not address:
        return
    with translation.override(settings.DEFAULT_SITE_LANGUAGE):
        subject = t("email.contact_message.subject")
        link = f"{settings.WAGTAILADMIN_BASE_URL.rstrip('/')}{reverse('messages:index')}"
        body = render_to_string("contact/new_message_email.txt", {"link": link})
    try:
        send_mail(subject, body, None, [address])
        record_success(MAIL)
    except Exception as error:  # noqa: BLE001 - the message is saved and counted in the admin menu
        logger.error("E-mail about a new message not sent: %s", type(error).__name__)
        record_mail_error(error)


def open_messages() -> int:
    return ContactMessage.objects.filter(handled_at__isnull=True).count()


def mark_done(message: ContactMessage, *, by) -> None:
    changed = ContactMessage.objects.filter(pk=message.pk, handled_at__isnull=True).update(
        handled_at=timezone.now(), handled_by=by
    )
    if changed:
        log(instance=message, action="contact.done", user=by, title=str(message))


def reopen(message: ContactMessage, *, by) -> None:
    changed = ContactMessage.objects.filter(pk=message.pk, handled_at__isnull=False).update(
        handled_at=None, handled_by=None
    )
    if changed:
        log(instance=message, action="contact.reopened", user=by, title=str(message))


def purge() -> int:
    """Delete finished messages after the period set by the practice; open ones stay until someone finishes them."""
    limit = timezone.now() - timedelta(days=ContactSettings.load().retention_days)
    return ContactMessage.objects.filter(handled_at__lt=limit).delete()[0]
