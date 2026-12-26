"""E-mails about the website account itself (confirmation, password change, deletion).

They go to the account address, also before it is confirmed, and carry no names or health data.
"""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import translation
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from config.language import supported
from config.site import site_url
from operations.jobs import MAIL, record_mail_error, record_success
from texts.catalog import t

from .tokens import email_verification_token, make_email_change_token

logger = logging.getLogger(__name__)

KINDS = {"email_verification", "email_change", "email_changed", "password_changed", "account_deleted", "invitation"}


def send_account_mail(address: str, kind: str, *, language: str | None = None, source=None, **context) -> None:
    """Send after the surrounding transaction commits; failures are logged without the address.

    Texts ``email.<kind>.*`` in ``language`` (the account's language; German if not given).
    ``source`` (e.g. the patient record) gets ``email_failed = True`` on failure for an admin warning.
    """
    if kind not in KINDS:
        raise ValueError(f"Unknown account e-mail kind: {kind}")
    with translation.override(supported(language) or settings.DEFAULT_SITE_LANGUAGE):
        subject = t(f"email.{kind}.subject")
        body = render_to_string(f"accounts/{kind}_email.txt", {"site_url": site_url(), **context})

    def send() -> None:
        try:
            send_mail(subject, body, None, [address])
            record_success(MAIL)
        except Exception as error:  # noqa: BLE001 - the account change itself is already saved
            if source is not None:
                source.email_failed = True
            logger.error("Account e-mail %s not sent: %s", kind, type(error).__name__)
            record_mail_error(error)

    transaction.on_commit(send)


def send_verification(user) -> None:
    send_account_mail(
        user.email,
        "email_verification",
        language=user.language,
        uid=urlsafe_base64_encode(force_bytes(user.pk)),
        token=email_verification_token.make_token(user),
    )


def send_email_change(user, new_email: str) -> None:
    """The confirmation link goes to the new address; until it is opened nothing changes."""
    token = make_email_change_token(user, new_email)
    send_account_mail(new_email, "email_change", language=user.language, token=token)


def send_email_changed(user, old_address: str) -> None:
    """Tell the previous address; it does not name the new one."""
    from cms.models import PracticeContact

    phone = PracticeContact.load().phone
    send_account_mail(old_address, "email_changed", language=user.language, practice_phone=phone)
