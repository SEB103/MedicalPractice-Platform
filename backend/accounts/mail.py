"""E-mails about the website account itself (confirmation, password change, deletion).

They go to the account address, also before it is confirmed, and carry no names or health data.
"""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import email_verification_token

logger = logging.getLogger(__name__)

SUBJECTS = {
    "email_verification": "Bitte bestätigen Sie Ihre E-Mail-Adresse",
    "password_changed": "Ihr Passwort wurde geändert",
    "account_deleted": "Ihr Konto wurde gelöscht",
    "invitation": "Einladung zu Ihrem Patientenkonto",
}


def send_account_mail(address: str, kind: str, *, source=None, **context) -> None:
    """Send after the surrounding transaction commits; failures are logged without the address.

    ``source`` (e.g. the patient record) gets ``email_failed = True`` on failure for an admin warning.
    """
    body = render_to_string(
        f"accounts/{kind}_email.txt", {"frontend_base_url": settings.FRONTEND_BASE_URL, **context}
    )

    def send() -> None:
        try:
            send_mail(SUBJECTS[kind], body, None, [address])
        except Exception as error:  # noqa: BLE001 - the account change itself is already saved
            if source is not None:
                source.email_failed = True
            logger.error("Account e-mail %s not sent: %s", kind, type(error).__name__)

    transaction.on_commit(send)


def send_verification(user) -> None:
    send_account_mail(
        user.email,
        "email_verification",
        uid=urlsafe_base64_encode(force_bytes(user.pk)),
        token=email_verification_token.make_token(user),
    )
