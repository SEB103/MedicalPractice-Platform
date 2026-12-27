"""Website invitations for patients the practice entered itself (closes the open item of ADR 0001).

The link carries a signed token bound to the patient, the moment of the last invitation and the
e-mail address. Re-sending, changing the address, blocking the patient or accepting it once makes
older links invalid; no extra table is needed.
"""

import hashlib
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.log_actions import log

from accounts.mail import send_account_mail

from .models import Patient
from .services import privacy_notice, set_reminders

SALT = "patients.invitation"
VALID_FOR = timedelta(days=7)


class InvitationError(Exception):
    """The link is invalid, expired, used or no longer matches the patient record."""


class AccountExists(InvitationError):
    """A website account already uses the invited address."""


def _address_taken(email: str) -> bool:
    return get_user_model().objects.filter(email__iexact=email.strip()).exists()


def can_invite(patient: Patient) -> str | None:
    """Why this patient cannot be invited (in the admin language), or ``None``."""
    if patient.user_id is not None:
        return _("The patient already has a website account.")
    if patient.status != Patient.Status.APPROVED:
        return _("Only approved patients can be invited.")
    if not patient.email:
        return _("Please enter an e-mail address first.")
    if _address_taken(patient.email):
        return _(
            "A website account already exists for this address. Please link the registration via “Possible match”."
        )
    return None


def _email_digest(email: str) -> str:
    """The token must not reveal the address (it may end up in logs); a short digest suffices."""
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:16]


def invitation_token(patient: Patient) -> str:
    return signing.TimestampSigner(salt=SALT).sign_object(
        {"p": patient.pk, "i": patient.invited_at.isoformat(), "e": _email_digest(patient.email)}
    )


def _log(patient: Patient, action: str, by) -> None:
    log(instance=patient, action=f"patients.{action}", user=by, title=f"Patient #{patient.pk}")


@transaction.atomic
def send_invitation(patient: Patient, *, by) -> None:
    reason = can_invite(patient)
    if reason:
        raise InvitationError(reason)
    patient.invited_at = timezone.now()
    patient.save(update_fields=["invited_at"])
    _log(patient, "invite", by)
    send_account_mail(patient.email, "invitation", source=patient, token=invitation_token(patient))


def _matching_patient(token: str, queryset) -> Patient:
    try:
        data = signing.TimestampSigner(salt=SALT).unsign_object(token, max_age=VALID_FOR)
        patient = queryset.get(pk=data["p"])
    except (signing.BadSignature, KeyError, TypeError, Patient.DoesNotExist) as error:
        raise InvitationError from error
    if (
        patient.user_id is not None
        or patient.status != Patient.Status.APPROVED
        or patient.invited_at is None
        or patient.invited_at.isoformat() != data.get("i")
        or _email_digest(patient.email) != data.get("e")
    ):
        raise InvitationError
    return patient


def patient_for_token(token: str) -> Patient:
    patient = _matching_patient(token, Patient.objects.all())
    if _address_taken(patient.email):
        raise AccountExists
    return patient


@transaction.atomic
def accept_invitation(
    token: str,
    password: str,
    language: str = "de",
    *,
    reminders_consent: bool = False,
    phone_reminders_consent: bool = False,
):
    """Create the login account for the invited patient; raises ``InvitationError`` or Django's
    ``ValidationError`` (password rules)."""
    patient = _matching_patient(token, Patient.objects.select_for_update())
    if _address_taken(patient.email):
        raise AccountExists
    User = get_user_model()
    validate_password(
        password, user=User(email=patient.email, first_name=patient.first_name, last_name=patient.last_name)
    )
    now = timezone.now()
    user = User.objects.create_user(email=patient.email, password=password, email_verified_at=now, language=language)
    patient.user = user
    patient.account_linked_at = now
    notice = privacy_notice(now)
    for field, value in notice.items():
        setattr(patient, field, value)
    patient.save(update_fields=["user", "account_linked_at", *notice])
    _log(patient, "invitation_accepted", user)
    if reminders_consent:  # an empty box does not withdraw a consent the practice has recorded
        set_reminders(patient, True, by=user)
    if phone_reminders_consent:
        set_reminders(patient, True, by=user, channel="phone")
    return user
