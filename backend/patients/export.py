"""Data subject access (Art. 15 DSGVO) and a machine-readable copy (Art. 20 DSGVO).

The export lists what MedicalPractice stores about one patient. Staff names are left out: the
patient learns *that* the practice acted, not which employee did.
"""

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.utils import timezone, translation
from wagtail.log_actions import registry
from wagtail.models import ModelLogEntry

from config.site import site_url

from .models import Patient

PERSONAL_FIELDS = [
    "first_name",
    "last_name",
    "birth_date",
    "email",
    "phone",
    "street",
    "postal_code",
    "city",
]


def _local(value) -> str:
    if value is None:
        return ""
    if hasattr(value, "tzinfo"):
        return timezone.localtime(value).strftime("%d.%m.%Y %H:%M")
    return value.strftime("%d.%m.%Y")


def _label(field: str) -> str:
    return str(Patient._meta.get_field(field).verbose_name)


def _history(patient: Patient, appointment_ids: list[int]) -> list[dict]:
    from appointments.models import Appointment

    entries = ModelLogEntry.objects.filter(
        Q(content_type=ContentType.objects.get_for_model(Patient), object_id=str(patient.pk))
        | Q(
            content_type=ContentType.objects.get_for_model(Appointment),
            object_id__in=[str(pk) for pk in appointment_ids],
        )
    ).order_by("timestamp", "pk")
    return [
        {"zeitpunkt": _local(entry.timestamp), "vorgang": str(registry.get_action_label(entry.action))}
        for entry in entries
    ]


def patient_data(patient: Patient) -> dict:
    """Everything stored about ``patient``, grouped in sections with German labels.

    The export is a German document for the patient, whatever language the staff member uses.
    """
    with translation.override("de"):
        return _patient_data(patient)


def _patient_data(patient: Patient) -> dict:
    from notifications.calls import LABELS as CALL_LABELS

    user = patient.user
    appointments = list(patient.appointments.select_related("service").order_by("start"))
    return {
        "erstellt_am": _local(timezone.now()),
        "praxis": settings.PRACTICE_NAME,
        "stammdaten": [
            {
                "feld": _label(field),
                "wert": _local(getattr(patient, field)) if field == "birth_date" else getattr(patient, field),
            }
            for field in PERSONAL_FIELDS
        ],
        "verwaltung": [
            {"feld": "Status", "wert": patient.get_status_display()},
            {"feld": "Herkunft", "wert": patient.get_source_display()},
            {"feld": _label("created_at"), "wert": _local(patient.created_at)},
            {"feld": _label("approved_at"), "wert": _local(patient.approved_at)},
            {"feld": _label("invited_at"), "wert": _local(patient.invited_at)},
            {"feld": _label("reminders_enabled"), "wert": "Ja" if patient.reminders_enabled else "Nein"},
            {"feld": _label("reminders_consent_at"), "wert": _local(patient.reminders_consent_at)},
            {"feld": _label("phone_reminders_enabled"), "wert": "Ja" if patient.phone_reminders_enabled else "Nein"},
            {"feld": _label("phone_reminders_consent_at"), "wert": _local(patient.phone_reminders_consent_at)},
            {"feld": _label("privacy_noticed_at"), "wert": _local(patient.privacy_noticed_at)},
            {"feld": _label("privacy_notice_version"), "wert": patient.privacy_notice_version},
        ],
        "website_konto": None
        if user is None
        else [
            {"feld": "E-Mail-Adresse (Anmeldung)", "wert": user.email},
            {"feld": "E-Mail bestätigt am", "wert": _local(user.email_verified_at)},
            {"feld": "Konto angelegt am", "wert": _local(user.date_joined)},
            {"feld": "Letzte Anmeldung", "wert": _local(user.last_login)},
            {"feld": _label("account_linked_at"), "wert": _local(patient.account_linked_at)},
        ],
        "termine": [
            {
                "beginn": _local(appointment.start),
                "ende": _local(appointment.end),
                "terminart": appointment.service.title if appointment.service else "",
                "status": str(appointment.display_label),
                "angelegt_ueber": "Praxis"
                if appointment.created_by_id and appointment.created_by_id != patient.user_id
                else "Website",
                "hinweis_an_patient": appointment.decline_reason,
            }
            for appointment in appointments
        ],
        "warteliste": [
            {
                "terminart": entry.service.title,
                "zeitraum": f"{_local(entry.date_from)} – {_local(entry.date_to)}",
                "eingetragen_am": _local(entry.created_at),
                "benachrichtigt_am": _local(entry.notified_at),
            }
            for entry in patient.waitlist.select_related("service")
        ],
        "anrufliste": [
            {
                "anlass": str(CALL_LABELS.get(call.kind, call.kind)),
                "termin": _local(call.start),
                "eingetragen_am": _local(call.created_at),
                "erledigt_am": _local(call.done_at),
            }
            for call in patient.calls.all()
        ],
        "verlauf": _history(patient, [a.pk for a in appointments]),
        "empfaenger_und_speicherdauer": (
            "Zwecke, Empfänger (z. B. Hosting- und E-Mail-Dienstleister) und Speicherdauer stehen in der "
            f"Datenschutzerklärung der Website: {site_url('/datenschutz')}"
        ),
    }
