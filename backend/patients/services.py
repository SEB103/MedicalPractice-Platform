"""Patient lifecycle: website registration, staff creation, approval and manual linking."""

from collections.abc import Iterable
from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.signing import BadSignature
from django.db import IntegrityError, transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.log_actions import log

from accounts.mail import send_account_mail, send_email_changed, send_verification
from accounts.tokens import email_change_token_matches, read_email_change_token
from notifications.services import notify_patient

from .models import Patient

LINKABLE_FIELDS = {"email", "phone", "street", "postal_code", "city"}
STAFF_CREATE_FIELDS = LINKABLE_FIELDS | {"reminders_enabled", "phone_reminders_enabled"}
# Fields and log actions of the two consents to reminders: by e-mail, and by phone or SMS.
REMINDER_CHANNELS = {
    "email": ("reminders_enabled", "reminders_consent_at", "reminders"),
    "phone": ("phone_reminders_enabled", "phone_reminders_consent_at", "phone_reminders"),
}


def privacy_notice(now=None) -> dict:
    """Proof that the patient took note of the Datenschutzhinweise (Art. 5 Abs. 2 DSGVO). Not a
    consent: booking is based on the treatment contract (Art. 6 Abs. 1 b, Art. 9 Abs. 2 h DSGVO)."""
    from cms.models import LegalPage

    return {
        "privacy_noticed_at": now or timezone.now(),
        "privacy_notice_version": LegalPage.notice_version(),
    }


def _log(patient: Patient, action: str, by) -> None:
    log(instance=patient, action=f"patients.{action}", user=by, title=f"Patient #{patient.pk}")


@transaction.atomic
def set_reminders(patient: Patient, enabled: bool, *, by, channel: str = "email", given_at=None) -> None:
    """Record or withdraw the consent to reminders (Art. 6 Abs. 1 a, Art. 9 Abs. 2 a DSGVO).

    The moment of the consent stays until it is withdrawn; the log says who gave or recorded it.
    """
    enabled_field, consent_field, action = REMINDER_CHANNELS[channel]
    changed = enabled != (getattr(patient, consent_field) is not None)
    setattr(patient, enabled_field, enabled)
    if changed:
        setattr(patient, consent_field, (given_at or timezone.now()) if enabled else None)
    patient.save(update_fields=[enabled_field, consent_field])
    if changed:
        by_patient = by is not None and by.pk == patient.user_id
        given = f"{action}_consent" if by_patient else f"{action}_consent_staff"
        _log(patient, given if enabled else f"{action}_withdrawn", by)


@transaction.atomic
def register_from_website(
    *,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    birth_date: date,
    phone: str = "",
    street: str = "",
    postal_code: str = "",
    city: str = "",
    language: str = "de",
    reminders_consent: bool = False,
    phone_reminders_consent: bool = False,
) -> Patient | None:
    """Create a pending website patient; ``None`` (and no change) if the e-mail is taken.

    ``language`` is the website language at registration, used for the patient's e-mails.
    """
    User = get_user_model()
    if User.objects.filter(email__iexact=email.strip()).exists():
        return None
    user = User.objects.create_user(email=email, password=password, language=language)
    patient = Patient.objects.create(
        user=user,
        email=user.email,
        first_name=first_name,
        last_name=last_name,
        birth_date=birth_date,
        phone=phone,
        street=street,
        postal_code=postal_code,
        city=city,
        status=Patient.Status.PENDING,
        source=Patient.Source.WEBSITE,
        **privacy_notice(),
    )
    _log(patient, "register", user)
    if reminders_consent:
        set_reminders(patient, True, by=user)
    if phone_reminders_consent:
        set_reminders(patient, True, by=user, channel="phone")
    send_verification(user)
    return patient


@transaction.atomic
def create_by_staff(*, by, first_name: str, last_name: str, birth_date: date, **contact) -> Patient:
    unknown = set(contact) - STAFF_CREATE_FIELDS
    if unknown:
        raise ValidationError(f"Unknown fields: {sorted(unknown)}")
    reminders = contact.pop("reminders_enabled", False)
    phone_reminders = contact.pop("phone_reminders_enabled", False)
    patient = Patient.objects.create(
        first_name=first_name,
        last_name=last_name,
        birth_date=birth_date,
        status=Patient.Status.APPROVED,
        source=Patient.Source.PRACTICE,
        created_by=by,
        approved_by=by,
        approved_at=timezone.now(),
        **contact,
    )
    _log(patient, "create", by)
    if reminders:
        set_reminders(patient, True, by=by)
    if phone_reminders:
        set_reminders(patient, True, by=by, channel="phone")
    return patient


def _refuse_if_blocked(patient: Patient) -> None:
    """Lifting a block needs its own permission: approving or rejecting must not do it."""
    if patient.status == Patient.Status.BLOCKED:
        raise ValidationError(_("The patient is blocked. Please lift the block first."))


@transaction.atomic
def approve(patient: Patient, *, by) -> Patient:
    _refuse_if_blocked(patient)
    newly_approved = patient.status != Patient.Status.APPROVED
    patient.status = Patient.Status.APPROVED
    patient.approved_by = by
    patient.approved_at = timezone.now()
    patient.save(update_fields=["status", "approved_by", "approved_at"])
    _log(patient, "approve", by)
    if newly_approved:
        notify_patient(patient, "registration_approved", source=patient)
    return patient


@transaction.atomic
def reject(patient: Patient, *, by) -> Patient:
    _refuse_if_blocked(patient)
    newly_rejected = patient.status != Patient.Status.REJECTED
    patient.status = Patient.Status.REJECTED
    patient.save(update_fields=["status"])
    _log(patient, "reject", by)
    if newly_rejected:
        notify_patient(patient, "registration_rejected", source=patient)
    return patient


@transaction.atomic
def block(patient: Patient, *, by, cancel_appointments: bool = False) -> list:
    """Block the patient and their login; returns the appointments cancelled on request."""
    from appointments.services import cancel_future_by_practice

    patient.status = Patient.Status.BLOCKED
    patient.save(update_fields=["status"])
    patient.waitlist.all().delete()
    _set_login(patient, active=False)
    _log(patient, "block", by)
    # Afterwards, so that the e-mails name the practice's phone number instead of a login link.
    return cancel_future_by_practice(patient, by=by) if cancel_appointments else []


@transaction.atomic
def unblock(patient: Patient, *, by) -> Patient:
    """Back to the status before the block: approved, or pending if never approved."""
    if patient.status != Patient.Status.BLOCKED:
        raise ValidationError(_("Only blocked patients can be unblocked."))
    patient.status = Patient.Status.APPROVED if patient.approved_at else Patient.Status.PENDING
    patient.save(update_fields=["status"])
    _set_login(patient, active=True)
    _log(patient, "unblock", by)
    return patient


@transaction.atomic
def reopen(patient: Patient, *, by) -> Patient:
    """Undo a rejection: the registration can be approved or linked again. Sends no e-mail."""
    if patient.status != Patient.Status.REJECTED:
        raise ValidationError(_("Only rejected registrations can be reopened."))
    patient.status = Patient.Status.PENDING
    patient.save(update_fields=["status"])
    _log(patient, "reopen", by)
    return patient


def _set_login(patient: Patient, *, active: bool) -> None:
    if patient.user_id:
        patient.user.is_active = active
        patient.user.save(update_fields=["is_active"])


def possible_matches(patient: Patient) -> QuerySet[Patient]:
    """Existing patients that may be the same person (same surname + birth date, or same e-mail)."""
    condition = Q(last_name__iexact=patient.last_name, birth_date=patient.birth_date)
    if patient.email:
        condition |= Q(email__iexact=patient.email)
    return Patient.objects.filter(condition).exclude(pk=patient.pk)


@transaction.atomic
def link_registration(registration: Patient, target: Patient, *, by, copy_fields: Iterable[str] = ()) -> Patient:
    """Attach a pending website registration's account to an existing patient record.

    The target record stays authoritative; only the explicitly chosen contact fields are copied.
    A consent to reminders given at registration moves along with its date, and so does the proof of the
    privacy notice unless the target has a later one.
    The registration's own patient row is deleted afterwards.
    """
    copy_fields = set(copy_fields)
    if copy_fields - LINKABLE_FIELDS:
        raise ValidationError("Only contact fields can be copied.")
    if (
        registration.source != Patient.Source.WEBSITE
        or registration.status != Patient.Status.PENDING
        or registration.user_id is None
    ):
        raise ValidationError("Only pending website registrations can be linked.")
    if target.pk == registration.pk or target.user_id is not None:
        raise ValidationError("The target patient already has a website account.")
    if target.status != Patient.Status.APPROVED:
        raise ValidationError("Only approved patients can be linked.")

    user = registration.user
    for field in copy_fields:
        setattr(target, field, getattr(registration, field))
    noticed_at = registration.privacy_noticed_at
    if noticed_at and (target.privacy_noticed_at is None or noticed_at > target.privacy_noticed_at):
        target.privacy_noticed_at = noticed_at
        target.privacy_notice_version = registration.privacy_notice_version
    registration.delete()
    target.user = user
    target.account_linked_at = timezone.now()
    target.save()
    _log(target, "link", by)
    for channel, (_enabled, consent_field, _action) in REMINDER_CHANNELS.items():
        if given_at := getattr(registration, consent_field):
            set_reminders(target, True, by=user, channel=channel, given_at=given_at)
    notify_patient(target, "registration_approved", source=target)
    return target


def is_staff_account(user) -> bool:
    return user.has_perm("wagtailadmin.access_admin") or user.is_staff or user.is_superuser


@transaction.atomic
def confirm_email_change(token: str) -> bool:
    """Use the new, now confirmed address for login and messages; ``False`` if the link is not valid.

    It is also not valid when another account has taken the address meanwhile.
    """
    try:
        data = read_email_change_token(token)
    except BadSignature:
        return False
    patient = Patient.objects.select_for_update().filter(user_id=data["u"]).first()
    user = get_user_model().objects.select_for_update().filter(pk=data["u"], is_active=True).first()
    if user is None or not email_change_token_matches(user, data) or is_staff_account(user):
        return False
    old_address = user.email
    user.email, user.email_verified_at = data["e"], timezone.now()
    try:
        with transaction.atomic():
            user.save(update_fields=["email", "email_verified_at"])
    except IntegrityError:
        return False
    if patient is not None:
        patient.email = user.email
        patient.save(update_fields=["email"])
        _log(patient, "email_changed", user)
    send_email_changed(user, old_address)
    return True


@transaction.atomic
def delete_own_account(user) -> None:
    """Delete a patient's website account at their request (password checked by the caller).

    Open requests and future appointments are cancelled. A registration the practice never
    approved is deleted completely; an approved patient's record and history stay with the
    practice (documentation duties), only the login is removed.
    """
    from appointments.models import Appointment
    from appointments.services import cancel_for_deleted_account

    address = user.email
    patient = Patient.objects.select_for_update().filter(user=user).first()
    record_kept = False
    if patient is not None:
        for appointment in Appointment.objects.select_for_update().filter(
            patient=patient,
            status__in=(Appointment.Status.REQUESTED, Appointment.Status.CONFIRMED),
            start__gt=timezone.now(),
        ):
            cancel_for_deleted_account(appointment, by=user)
        record_kept = patient.approved_at is not None
        if record_kept:
            patient.waitlist.all().delete()  # the entries of a deleted record go with it
            patient.user = None
            patient.save(update_fields=["user"])
            _log(patient, "account_deleted", user)
        else:
            patient.delete()
    user.delete()
    send_account_mail(address, "account_deleted", language=user.language, record_kept=record_kept)
