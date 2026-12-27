"""The call list: whom the practice has to phone today.

Two sources: ``CallTask`` for decisions no e-mail told the patient about, and confirmed appointments
whose patients want a reminder by phone or SMS. Reminder calls are worked out from the appointments, so
cancelled or moved ones disappear by themselves.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from urllib.parse import quote

from django.conf import settings
from django.db.models import Q
from django.utils import dateformat, timezone, translation
from django.utils.translation import gettext_lazy as _
from wagtail.log_actions import log

from appointments.availability import ScheduleData, local_dt
from appointments.models import Appointment
from cms.models import PracticeContact
from config.language import patient_language
from patients.models import Patient
from practice.models import ScheduleSettings
from texts.catalog import t

from .models import CallTask, MessageSettings

REMINDER = "appointment_reminder"
LABELS = {
    "registration_approved": _("Registration approved"),
    "registration_rejected": _("Registration rejected"),
    "appointment_confirmed": _("Appointment confirmed"),
    "appointment_declined": _("Appointment declined"),
    "appointment_cancelled": _("Appointment cancelled"),
    "appointment_rescheduled": _("Appointment moved"),
    "waitlist_slot": _("Waiting list: a time is free"),
    REMINDER: _("Reminder of the appointment"),
}
# Not in the list: bookings by staff (they are talking to the patient) and what patients did themselves.
CALL_KINDS = set(LABELS) - {REMINDER}
S = Appointment.Status
# News about an appointment is out of date once its status has changed again.
CURRENT = (
    Q(appointment=None)
    | Q(kind__in=("appointment_confirmed", "appointment_rescheduled"), appointment__status=S.CONFIRMED)
    | Q(kind="appointment_declined", appointment__status__in=(S.DECLINED, S.CANCELLED))
    | Q(kind="appointment_cancelled", appointment__status=S.CANCELLED)
)
LOOK_BACK = 14  # days: how far a reminder call moves forward when the practice is closed
KEEP_DONE = timedelta(days=30)


@dataclass
class Call:
    key: str
    kind: str
    patient: Patient
    start: datetime | None
    done_at: datetime | None = None
    sms_text: str = ""

    @property
    def label(self):
        return LABELS.get(self.kind, self.kind)

    @property
    def number(self) -> str:
        digits = "".join(char for char in self.patient.phone if char.isdigit())
        return f"+{digits}" if digits and self.patient.phone.strip().startswith("+") else digits

    @property
    def tel_url(self) -> str:
        return f"tel:{self.number}" if self.number else ""

    @property
    def sms_url(self) -> str:
        """Opens the text on the phone of the practice; ``?&`` is understood by Android and iPhone."""
        return f"sms:{self.number}?&body={quote(self.sms_text)}" if self.number and self.sms_text else ""


def add(patient: Patient, kind: str, *, appointment: Appointment | None = None, start=None) -> None:
    """Put a patient on the list; newer news about the same appointment replaces older ones."""
    if kind not in CALL_KINDS:
        return
    if appointment is not None:
        CallTask.objects.filter(appointment=appointment, done_at=None).delete()
    CallTask.objects.create(patient=patient, kind=kind, appointment=appointment, start=start)


def _reminder_text(appointment: Appointment, phone: str) -> str:
    """Like an e-mail, an SMS is not confidential: no name and no type of appointment."""
    start = timezone.localtime(appointment.start, timezone.get_default_timezone())
    with translation.override(patient_language(appointment.patient)):
        return t(
            "sms.appointment_reminder",
            practice=settings.PRACTICE_NAME,
            date=dateformat.format(start, t("email.format.day")),
            time=dateformat.format(start, t("email.format.time")),
            phone=phone,
        ).strip()


def _reminder_call(appointment: Appointment, phone: str) -> Call:
    return Call(
        key=f"reminder-{appointment.pk}",
        kind=REMINDER,
        patient=appointment.patient,
        start=appointment.start,
        done_at=appointment.reminder_called_at,
        sms_text=_reminder_text(appointment, phone),
    )


def _call_day(day: date, days_before: int, schedule: ScheduleData) -> date:
    """``days_before`` the appointment, or the last day before that with consultation hours."""
    wanted = day - timedelta(days=days_before)
    for back in range(LOOK_BACK + 1):
        if schedule.windows(wanted - timedelta(days=back)):
            return wanted - timedelta(days=back)
    return wanted


def _due_reminders(now: datetime) -> list[Appointment]:
    from .reminders import gets_reminder_email

    message_settings, days = MessageSettings.load(), ScheduleSettings.load().reminder_days_before
    if not message_settings.reminder_calls or days == 0:
        return []
    today = timezone.localdate(now)
    last_day = today + timedelta(days=days + LOOK_BACK)
    candidates = list(
        Appointment.objects.filter(
            status=S.CONFIRMED,
            reminder_called_at=None,
            start__gt=now,
            start__lt=local_dt(last_day + timedelta(days=1), time.min),
            patient__phone_reminders_consent_at__isnull=False,
        )
        .select_related("patient__user")
        .order_by("start")
    )
    if not candidates:
        return []
    schedule = ScheduleData.load(today - timedelta(days=days + LOOK_BACK), last_day)
    due = []
    for appointment in candidates:
        call_day = _call_day(timezone.localdate(appointment.start), days, schedule)
        # Booked or confirmed on that day or later: the patient has just heard about it.
        fresh = timezone.localdate(appointment.updated_at) >= call_day
        if call_day <= today and not fresh and not gets_reminder_email(appointment.patient, message_settings):
            due.append(appointment)
    return due


def _task_call(task: CallTask) -> Call:
    return Call(f"task-{task.pk}", task.kind, task.patient, task.start, task.done_at)


def _open_tasks(now: datetime):
    return CallTask.objects.filter(CURRENT, Q(start=None) | Q(start__gt=now), done_at=None)


def open_calls(now: datetime | None = None) -> list[Call]:
    now = now or timezone.now()
    phone = PracticeContact.load().phone
    return [_task_call(task) for task in _open_tasks(now).select_related("patient")] + [
        _reminder_call(appointment, phone) for appointment in _due_reminders(now)
    ]


def open_count(now: datetime | None = None) -> int:
    now = now or timezone.now()
    return _open_tasks(now).count() + len(_due_reminders(now))


def done_today() -> list[Call]:
    today = local_dt(timezone.localdate(), time.min)
    phone = PracticeContact.load().phone
    calls = [_task_call(task) for task in CallTask.objects.filter(done_at__gte=today).select_related("patient")]
    reminded = Appointment.objects.filter(reminder_called_at__gte=today).select_related("patient__user")
    calls += [_reminder_call(appointment, phone) for appointment in reminded]
    return sorted(calls, key=lambda call: call.done_at, reverse=True)


def _set_done(key: str, moment: datetime | None, by) -> Patient | None:
    """Returns the patient, or ``None`` if somebody else was faster or the entry no longer exists."""
    source, _sep, pk = key.partition("-")
    if not pk.isdigit():
        return None
    if source == "task":
        rows, field = CallTask.objects.filter(pk=pk), "done_at"
        values = {"done_at": moment, "done_by": by if moment else None}
    elif source == "reminder":
        rows, field = Appointment.objects.filter(pk=pk, patient__isnull=False), "reminder_called_at"
        values = {"reminder_called_at": moment}
    else:
        return None
    if not rows.filter(**{f"{field}__isnull": moment is not None}).update(**values):
        return None
    return rows.select_related("patient").get().patient


def finish(key: str, *, by) -> bool:
    patient = _set_done(key, timezone.now(), by)
    if patient:
        log(instance=patient, action="patients.called", user=by, title=f"Patient #{patient.pk}")
    return patient is not None


def reopen(key: str, *, by) -> bool:
    patient = _set_done(key, None, by)
    if patient:
        log(instance=patient, action="patients.call_reopened", user=by, title=f"Patient #{patient.pk}")
    return patient is not None


def purge(now: datetime | None = None) -> int:
    """Delete finished calls after 30 days, and open ones 30 days after the time they were about."""
    limit = (now or timezone.now()) - KEEP_DONE
    return CallTask.objects.filter(Q(done_at__lt=limit) | Q(done_at=None, start__lt=limit)).delete()[0]
