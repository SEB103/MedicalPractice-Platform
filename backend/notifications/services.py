"""E-mails that tell patients about decisions of the practice.

E-mail is not confidential: messages contain only the decision, date and time. Never add names,
the type of appointment or the practice's explanation; patients read those after signing in.
"""

import logging

from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMessage
from django.db import models, transaction
from django.template.loader import render_to_string
from django.utils import timezone, translation
from django.utils.translation import gettext_lazy as _

from cms.models import FirstVisit, PracticeContact
from config.language import patient_language
from config.site import site_url
from operations.jobs import MAIL, record_mail_error, record_success
from patients.models import Patient
from texts.catalog import t

from . import ics
from .models import MessageSettings

logger = logging.getLogger(__name__)

# Confirmations of a new patient's appointment repeat the first-visit hint (admin: "First visit").
FIRST_VISIT_KINDS = {"appointment_confirmed", "appointment_booked"}

KINDS = {
    "registration_approved",
    "registration_rejected",
    "appointment_confirmed",
    "appointment_declined",
    "appointment_cancelled",
    "appointment_rescheduled",
    "appointment_booked",
    "appointment_reminder",
    "appointment_cancelled_by_patient",
    "appointment_move_withdrawn",
    "waitlist_slot",
}


def notify_patient(patient: Patient | None, kind: str, *, source: models.Model, **context) -> None:
    """Send an e-mail once the decision is saved; a mail failure never undoes the decision.

    ``source`` is the changed record: on failure it gets ``email_failed = True`` for the admin.
    Whoever gets no e-mail about a decision appears in the call list (``notifications.calls``).
    """
    if patient is None:
        return
    switched_off = not MessageSettings.load().decision_emails
    if switched_off or not recipient(patient):
        source.email_switched_off = switched_off
        # An unconfirmed account address gets nothing: staff should phone the patient instead.
        source.email_unconfirmed = bool(patient.user) and not switched_off
        _add_call(patient, kind, context)
        return
    transaction.on_commit(lambda: _send_safely(patient, kind, source, context))


def _add_call(patient: Patient, kind: str, context: dict) -> None:
    from . import calls

    calls.add(patient, kind, appointment=context.get("appointment"), start=context.get("start"))


def recipient(patient: Patient) -> str:
    """The confirmed account address, or the address the practice entered; ``""`` if none."""
    if patient.user:
        return patient.user.email if patient.user.email_verified_at else ""
    return patient.email


def send_now(patient: Patient, kind: str, *, appointment=None, **context) -> None:
    """Render and send one e-mail immediately; raises if sending fails.

    With ``appointment``, e-mails about appointments carry a calendar file (``notifications.ics``).
    Subject, body and calendar file use the patient's language (texts ``email.<kind>.*``, ADR 0006).
    """
    if kind not in KINDS:
        raise ValueError(f"Unknown e-mail kind: {kind}")
    # Blocked patients cannot sign in and get the practice's phone number instead of a link.
    context["has_account"] = bool(patient.user and patient.user.is_active)
    if kind in FIRST_VISIT_KINDS and patient.first_visit:
        first_visit = FirstVisit.load()
        context["first_visit"] = {"hint": first_visit.hint, "has_form": first_visit.form_document_id is not None}
    # Staff may use another admin language or time zone; patients get their language, local time.
    language = patient_language(patient)
    with translation.override(language), timezone.override(settings.TIME_ZONE):
        subject = t(f"email.{kind}.subject")
        body = render_to_string(
            f"notifications/{kind}.txt",
            {
                **context,
                "site_url": site_url(),
                "practice_phone": PracticeContact.load().phone,
            },
        )
    message = EmailMessage(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient(patient)])
    method = ics.method_for(kind, appointment) if appointment is not None else None
    if method:
        content = ics.calendar_file(appointment, method=method, now=timezone.now(), language=language)
        message.attach(ics.FILENAME, content, f"text/calendar; method={method}")
    message.send()
    record_success(MAIL)


def log_failure(kind: str, source: models.Model, error: Exception) -> None:
    # SMTP errors may contain the address: log only the error type and the anonymous record.
    logger.error("E-mail %s for %s not sent: %s", kind, source, type(error).__name__)
    record_mail_error(error)


def _send_safely(patient: Patient, kind: str, source: models.Model, context: dict) -> None:
    try:
        send_now(patient, kind, **context)
    except Exception as error:
        source.email_failed = True
        log_failure(kind, source, error)
        _add_call(patient, kind, context)


def warn_if_email_failed(request, source: models.Model) -> None:
    if getattr(source, "email_failed", False):
        messages.warning(
            request,
            _("The change is saved, but the e-mail could not be sent. Please inform the patient by phone."),
        )
    elif getattr(source, "email_switched_off", False):
        messages.info(
            request,
            _("The change is saved. E-mails about decisions are switched off: please inform the patient by phone."),
        )
    elif getattr(source, "email_unconfirmed", False):
        messages.warning(
            request,
            _(
                "The change is saved. The patient has not yet confirmed their e-mail address and receives "
                "no e-mail. Please inform them by phone."
            ),
        )
