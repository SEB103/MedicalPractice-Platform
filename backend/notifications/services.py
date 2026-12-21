"""E-mails that tell patients about decisions of the practice.

E-mail is not confidential: messages contain only the decision, date and time. Never add names,
the type of appointment or the practice's explanation; patients read those after signing in.
"""

import logging

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.db import models, transaction
from django.template.loader import render_to_string
from django.utils import timezone, translation

from cms.models import PracticeContact
from patients.models import Patient

logger = logging.getLogger(__name__)

SUBJECTS = {
    "registration_approved": "Ihre Registrierung ist freigegeben",
    "registration_rejected": "Zu Ihrer Registrierung",
    "appointment_confirmed": "Ihr Termin ist bestätigt",
    "appointment_declined": "Zu Ihrer Terminanfrage",
    "appointment_cancelled": "Ihr Termin wurde abgesagt",
    "appointment_rescheduled": "Ihr Termin wurde verschoben",
    "appointment_booked": "Ihr Termin in unserer Praxis",
}


def notify_patient(patient: Patient | None, kind: str, *, source: models.Model, **context) -> None:
    """Send an e-mail once the decision is saved; a mail failure never undoes the decision.

    ``source`` is the changed record: on failure it gets ``email_failed = True`` for the admin.
    """
    if patient is None:
        return
    address = patient.user.email if patient.user else patient.email
    if not address:
        return
    # Blocked patients cannot sign in and get the practice's phone number instead of a link.
    context["has_account"] = bool(patient.user and patient.user.is_active)
    transaction.on_commit(lambda: _send(address, kind, source, context))


def _send(address: str, kind: str, source: models.Model, context: dict) -> None:
    try:
        # Staff may use another admin language or time zone; patients always get German local time.
        with translation.override(settings.LANGUAGE_CODE), timezone.override(settings.TIME_ZONE):
            body = render_to_string(
                f"notifications/{kind}.txt",
                {
                    **context,
                    "frontend_base_url": settings.FRONTEND_BASE_URL,
                    "practice_phone": PracticeContact.load().phone,
                },
            )
        send_mail(SUBJECTS[kind], body, settings.DEFAULT_FROM_EMAIL, [address])
    except Exception as error:
        source.email_failed = True
        # SMTP errors may contain the address: log only the error type and the anonymous record.
        logger.error("E-mail %s for %s not sent: %s", kind, source, type(error).__name__)


def warn_if_email_failed(request, source: models.Model) -> None:
    if getattr(source, "email_failed", False):
        messages.warning(
            request,
            "Die Änderung ist gespeichert, aber die E-Mail konnte nicht gesendet werden. "
            "Bitte informieren Sie den Patienten telefonisch.",
        )
