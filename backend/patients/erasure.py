"""Erasure of a patient at their request (Art. 17 DSGVO), done by the Praxisleitung.

Everything MedicalPractice stores about the person goes: record, website account and all
appointments. Future appointments are cancelled first, so the patient gets the usual cancellation
e-mail once the erasure is committed. Audit log entries stay; their labels never contained names
("Patient #12", "Termin #34"), and the final entry records only the number.
"""

from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone
from wagtail.log_actions import log

from .models import Patient


@dataclass
class ErasureResult:
    patient_id: int
    appointments_deleted: int
    cancelled: int
    account_deleted: bool


def confirmation_matches(patient: Patient, typed: str) -> bool:
    return typed.strip().casefold() == patient.last_name.strip().casefold()


@transaction.atomic
def erase_patient(patient: Patient, *, by) -> ErasureResult:
    from appointments import services as booking
    from appointments.models import Appointment

    patient = Patient.objects.select_for_update(of=("self",)).select_related("user").get(pk=patient.pk)
    user = patient.user
    cancelled = 0
    for appointment in Appointment.objects.select_for_update(of=("self",)).select_related("patient__user").filter(
        patient=patient,
        status__in=(Appointment.Status.REQUESTED, Appointment.Status.CONFIRMED),
        start__gt=timezone.now(),
    ):
        booking.cancel_by_practice(appointment, by=by)
        cancelled += 1
    log(instance=patient, action="patients.erased", user=by, title=f"Patient #{patient.pk}")
    deleted, _ = Appointment.objects.filter(patient=patient).delete()
    pk = patient.pk
    patient.delete()
    account_deleted = False
    # Staff accounts are never removed here, even if one was linked by mistake.
    if user is not None and not user.is_superuser and not user.groups.exists():
        user.delete()
        account_deleted = True
    return ErasureResult(pk, deleted, cancelled, account_deleted)
