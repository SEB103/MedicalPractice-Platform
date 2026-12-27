"""Appointment state changes for patients and practice staff.

A request to move a *confirmed* appointment leaves it untouched: the new time is a request with
``replaces`` set, and only its confirmation cancels the old appointment, in the same transaction.
"""

from datetime import datetime, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.log_actions import log

from notifications.services import notify_patient
from patients.models import Patient
from practice.models import ScheduleSettings, Service
from texts.catalog import t

from .availability import available_slots
from .models import Appointment

S = Appointment.Status


class BookingError(Exception):
    """A booking rule was broken; the message is the text ``errors.api.<code>`` (ADR 0006)."""

    code = "booking_error"

    def __init__(self, message: str | None = None):
        super().__init__(message or t(f"errors.api.{self.code}"))


class SlotUnavailable(BookingError):
    code = "slot_unavailable"


class TooManyOpenRequests(BookingError):
    code = "too_many_open_requests"


class NotChangeable(BookingError):
    code = "not_changeable"


class PatientNotApproved(BookingError):
    code = "patient_not_approved"


def _log(appointment: Appointment, action: str, by) -> None:
    log(instance=appointment, action=f"appointments.{action}", user=by, title=str(appointment))


def _notify(appointment: Appointment, kind: str, **context) -> None:
    """Tell the patient about a decision, but only while the appointment is still ahead."""
    if appointment.start > timezone.now():
        notify_patient(
            appointment.patient,
            kind,
            source=appointment,
            appointment=appointment,
            start=appointment.start,
            **context,
        )


def _create(**fields) -> Appointment:
    try:
        with transaction.atomic():
            return Appointment.objects.create(**fields)
    except IntegrityError as error:
        raise SlotUnavailable() from error


def _span(service: Service, start: datetime) -> dict:
    end = start + timedelta(minutes=service.duration_minutes)
    buffer = timedelta(minutes=ScheduleSettings.load().buffer_minutes)
    return {"start": start, "end": end, "occupied_until": end + buffer}


def _lock(appointment: Appointment) -> None:
    """Lock an appointment with its move partners (always in the same order) and reload its state."""
    family = Q(pk=appointment.pk) | Q(replaces=appointment.pk)
    if appointment.replaces_id:
        family |= Q(pk=appointment.replaces_id)
    list(Appointment.objects.select_for_update().filter(family).order_by("pk"))
    appointment.refresh_from_db(fields=["status", "replaces"])


def _cancel(appointment: Appointment, by, action: str = "cancel", *, moved: bool = False) -> None:
    """Cancel without an e-mail: the patient hears about the change that caused it.

    ``moved``: another time takes its place, so the statistics do not count it as cancelled.
    """
    appointment.status = S.CANCELLED
    appointment.moved = moved
    appointment.save(update_fields=["status", "moved", "updated_at"])
    _log(appointment, action, by)


def patient_can_change(appointment: Appointment) -> bool:
    """Patients may cancel or move active appointments until the day before."""
    return appointment.status in (S.REQUESTED, S.CONFIRMED) and (
        timezone.localdate(appointment.start) > timezone.localdate()
    )


@transaction.atomic
def request_appointment(
    patient: Patient, service: Service, start: datetime, *, replaces: Appointment | None = None
) -> Appointment:
    if patient.status != Patient.Status.APPROVED:
        raise PatientNotApproved()
    # The patient's own request that the new one supersedes; its time is free for the new one.
    superseded = None
    if replaces is not None:
        _lock(replaces)
        if replaces.patient_id != patient.pk or not patient_can_change(replaces):
            raise NotChangeable()
        if replaces.status == S.CONFIRMED:
            superseded = replaces.pending_move
        else:
            superseded, replaces = replaces, replaces.kept_original or replaces
    if not service.is_active or start not in available_slots(service, timezone.localdate(start), exclude=superseded):
        raise SlotUnavailable()
    open_requests = Appointment.objects.filter(patient=patient, status=S.REQUESTED, start__gt=timezone.now())
    if superseded is not None:
        open_requests = open_requests.exclude(pk=superseded.pk)
    if open_requests.count() >= ScheduleSettings.load().max_open_requests:
        raise TooManyOpenRequests()
    if superseded is not None:
        _cancel(superseded, patient.user, moved=True)
    appointment = _create(
        patient=patient,
        service=service,
        status=S.REQUESTED,
        replaces=replaces,
        booked_online=replaces.booked_online if replaces else True,
        created_by=patient.user,
        **_span(service, start),
    )
    _log(appointment, "request", patient.user)
    return appointment


@transaction.atomic
def cancel_by_patient(appointment: Appointment, patient: Patient) -> Appointment:
    """Cancel an appointment and an open request to move it, or only withdraw a request."""
    _lock(appointment)
    if appointment.patient_id != patient.pk or not patient_can_change(appointment):
        raise NotChangeable()
    kept, move = appointment.kept_original, appointment.pending_move
    _cancel(appointment, patient.user, "patient_cancel")
    if move:
        _cancel(move, patient.user)
    if kept:
        _notify(appointment, "appointment_move_withdrawn", kept_start=kept.start)
    else:
        _notify(appointment, "appointment_cancelled_by_patient")
    return appointment


def cancel_for_deleted_account(appointment: Appointment, *, by) -> Appointment:
    """Cancellation when the patient deletes their account: logged like a patient's cancellation."""
    _cancel(appointment, by, "patient_cancel")
    return appointment


def _set_status(appointment: Appointment, status: str, by, action: str, *, allowed, **extra):
    if appointment.status not in allowed:
        raise NotChangeable()
    appointment.status = status
    for field, value in extra.items():
        setattr(appointment, field, value)
    appointment.save(update_fields=["status", "updated_at", *extra])
    _log(appointment, action, by)
    return appointment


@transaction.atomic
def confirm(appointment: Appointment, *, by) -> Appointment:
    """Confirm a request; a confirmed move cancels the old appointment unless either has passed."""
    _lock(appointment)
    old = appointment.kept_original if appointment.start > timezone.now() else None
    _set_status(appointment, S.CONFIRMED, by, "confirm", allowed=(S.REQUESTED,))
    if old:
        _cancel(old, by, "reschedule", moved=True)
        _notify(appointment, "appointment_rescheduled", old_start=old.start, requested=True)
    else:
        _notify(appointment, "appointment_confirmed")
    return appointment


def _notify_declined(appointment: Appointment) -> None:
    old = appointment.replaces
    kept = appointment.kept_original
    _notify(
        appointment,
        "appointment_declined",
        has_note=bool(appointment.decline_reason),
        kept_start=kept.start if kept else None,
        replaced=bool(old and old.status == S.CANCELLED),
    )


@transaction.atomic
def decline(appointment: Appointment, *, by, reason: str = "") -> Appointment:
    _lock(appointment)
    _set_status(appointment, S.DECLINED, by, "decline", allowed=(S.REQUESTED,), decline_reason=reason[:200])
    _notify_declined(appointment)
    return appointment


@transaction.atomic
def cancel_by_practice(appointment: Appointment, *, by) -> Appointment:
    """Cancel an appointment. An open request to move it stays: the patient may still get that time."""
    _lock(appointment)
    _set_status(appointment, S.CANCELLED, by, "cancel", allowed=(S.REQUESTED, S.CONFIRMED, S.BLOCKED))
    if appointment.kept_original:
        _notify_declined(appointment)
    else:
        _notify(appointment, "appointment_cancelled")
    return appointment


def cancel_future_by_practice(patient: Patient, *, by) -> list[Appointment]:
    """Cancel all open requests and future appointments of a patient, with the usual e-mails."""
    appointments = list(
        Appointment.objects.select_for_update(of=("self",))
        .select_related("patient__user")
        .filter(patient=patient, status__in=(S.REQUESTED, S.CONFIRMED), start__gt=timezone.now())
    )
    # Confirmed ones first: a cancelled request must not announce that the old appointment stays.
    for appointment in sorted(appointments, key=lambda a: a.status == S.REQUESTED):
        cancel_by_practice(appointment, by=by)
    return appointments


def mark_no_show(appointment: Appointment, *, by) -> Appointment:
    if appointment.start > timezone.now():
        raise NotChangeable()
    return _set_status(appointment, S.NO_SHOW, by, "no_show", allowed=(S.CONFIRMED,))


@transaction.atomic
def undo_no_show(appointment: Appointment, *, by) -> Appointment:
    """The patient did come: back to confirmed (shown as attended), without an e-mail."""
    _lock(appointment)
    try:
        with transaction.atomic():
            return _set_status(appointment, S.CONFIRMED, by, "no_show_undone", allowed=(S.NO_SHOW,))
    except IntegrityError as error:
        # A no-show gives its time free, so something else may have been entered there since.
        raise SlotUnavailable(
            _("Another entry now occupies this time. Cancel or move that entry first, then undo the no-show.")
        ) from error


@transaction.atomic
def book_by_staff(patient: Patient, service: Service, start: datetime, *, by) -> Appointment:
    """Staff bookings (e.g. by phone) are confirmed directly and may use any free time."""
    appointment = _create(patient=patient, service=service, status=S.CONFIRMED, created_by=by, **_span(service, start))
    _log(appointment, "book", by)
    _notify(appointment, "appointment_booked")
    return appointment


@transaction.atomic
def block_time(start: datetime, end: datetime, *, by) -> Appointment:
    if end <= start:
        raise NotChangeable(_("The end must be after the start."))
    appointment = _create(status=S.BLOCKED, start=start, end=end, occupied_until=end, created_by=by)
    _log(appointment, "block", by)
    return appointment


@transaction.atomic
def reschedule_by_staff(appointment: Appointment, start: datetime, *, by) -> Appointment:
    """Move directly to any free time; also ends an open request to move the same appointment."""
    _lock(appointment)
    if appointment.status not in (S.REQUESTED, S.CONFIRMED) or appointment.service is None:
        raise NotChangeable()
    old, move = appointment.kept_original, appointment.pending_move
    for replaced in filter(None, (appointment, old, move)):
        _cancel(replaced, by, moved=True)
    new = _create(
        patient=appointment.patient,
        service=appointment.service,
        status=S.CONFIRMED,
        replaces=appointment,
        booked_online=appointment.booked_online,
        created_by=by,
        **_span(appointment.service, start),
    )
    _log(new, "reschedule", by)
    _notify(new, "appointment_rescheduled", old_start=(old or appointment).start)
    return new
