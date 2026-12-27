"""What is wrong with the server right now, and the e-mail to the technical administrator about it.

If the mail server or the whole server is down, no e-mail arrives: an external monitor has to watch
``/api/v1/health/ready/`` as well (deployment/README.md).
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone, translation
from django.utils.formats import date_format
from django.utils.translation import gettext_lazy as _

from notifications.scheduler import JOBS

from . import jobs
from .models import JobRun, SystemAlert

logger = logging.getLogger(__name__)

SCHEDULER_SILENT_AFTER = timedelta(minutes=5)
BACKUP_TOO_OLD_AFTER = timedelta(hours=26)

BACKUP_TEXTS = {
    jobs.BACKUP: _("The backup failed or is too old. Last successful backup: %(when)s."),
    jobs.OFFSITE: _("The copy of the backup outside the server failed or is too old. Last successful copy: %(when)s."),
}
JOB_LABELS = {
    "reminders": _("Appointment reminders"),
    "waitlist": _("E-mails to the waiting list"),
    "stale-registrations": _("Deleting old registrations"),
    "login-attempts": _("Deleting old login attempts"),
    "expired-cache": _("Deleting expired request counters"),
    "old-appointments": _("Deleting past appointments"),
    "old-waitlist": _("Deleting old waiting list entries"),
    "old-messages": _("Deleting old messages of the contact form"),
    "old-calls": _("Deleting finished calls"),
    "system-check": _("System check"),
}


@dataclass(frozen=True)
class Problem:
    code: str
    text: str


def scheduler_alive(now: datetime | None = None) -> bool:
    now = now or timezone.now()
    return JobRun.objects.filter(name=jobs.SCHEDULER, last_success_at__gt=now - SCHEDULER_SILENT_AFTER).exists()


def _when(moment: datetime | None) -> str:
    if moment is None:
        return str(_("never"))
    return date_format(timezone.localtime(moment), "SHORT_DATETIME_FORMAT")


def _overdue(run: JobRun, now: datetime, limit: timedelta) -> bool:
    return now - (run.last_success_at or run.created_at) > limit


def problems(now: datetime | None = None) -> list[Problem]:
    now = now or timezone.now()
    runs = {run.name: run for run in JobRun.objects.all()}
    found = []
    if scheduler_alive(now):
        # The scheduler also reads the result of the backup: without it both would be out of date.
        for name, text in BACKUP_TEXTS.items():
            run = runs.get(name)
            if run and (run.failing or _overdue(run, now, BACKUP_TOO_OLD_AFTER)):
                found.append(Problem(name, text % {"when": _when(run.last_success_at)}))
        for job in JOBS:
            run = runs.get(job.name)
            if run and _overdue(run, now, 2 * (job.every or timedelta(days=1))):
                text = _("A task does not run as planned: %(task)s. Last successful run: %(when)s.")
                values = {"task": JOB_LABELS[job.name], "when": _when(run.last_success_at)}
                found.append(Problem(f"job:{job.name}", text % values))
    elif jobs.SCHEDULER in runs or not settings.DEBUG:  # local development runs without a scheduler
        found.append(
            Problem(
                jobs.SCHEDULER,
                str(_("The scheduler is not running: no reminders are sent and backups are not checked.")),
            )
        )
    mail = runs.get(jobs.MAIL)
    if mail and mail.failing:
        text = _("E-mails cannot be sent (%(error)s). Last failed attempt: %(when)s.")
        found.append(Problem(jobs.MAIL, text % {"error": mail.last_error, "when": _when(mail.last_error_at)}))
    return found


def read_backup_status() -> None:
    """Copy the times from the ``status.json`` files of the backup containers into the database.

    So only the scheduler needs the backup folder, not the web server.
    """
    for name, path in ((jobs.BACKUP, settings.BACKUP_STATUS_FILE), (jobs.OFFSITE, settings.OFFSITE_STATUS_FILE)):
        if path:
            _read_status_file(name, Path(path))
        else:
            JobRun.objects.filter(name=name).delete()  # switched off: no longer expected


def _read_status_file(name: str, path: Path) -> None:
    run, _created = JobRun.objects.get_or_create(name=name)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        times = {key: data[key] and datetime.fromisoformat(data[key]) for key in ("last_success", "last_error")}
    except (OSError, ValueError, TypeError, KeyError) as error:
        logger.warning("%s status not readable: %s", name, type(error).__name__)
        return
    run.last_success_at, run.last_error_at = times["last_success"], times["last_error"]
    run.save(update_fields=["last_success_at", "last_error_at"])


def check_and_alert() -> list[Problem]:
    """One e-mail to ``ALERT_EMAIL`` when a problem appears and one when it is resolved."""
    read_backup_status()
    with translation.override(settings.DEFAULT_SITE_LANGUAGE):
        current = problems()
        for problem in current:
            logger.warning("system problem: %s", problem.code)
        if settings.ALERT_EMAIL:
            _alert(current)
    return current


def _alert(current: list[Problem]) -> None:
    open_codes = {problem.code for problem in current}
    known = {alert.code: alert for alert in SystemAlert.objects.all()}
    new = [problem for problem in current if problem.code not in known]
    # A silent scheduler hides the state of its jobs: nothing counts as resolved then.
    resolved = [] if jobs.SCHEDULER in open_codes else [a for code, a in known.items() if code not in open_codes]
    if not new and not resolved:
        return
    title = _("Technical problem") if new else _("Technical problem resolved")
    parts = []
    if new:
        parts.append("\n- ".join([str(_("New problem:")), *(problem.text for problem in new)]))
    if resolved:
        parts.append("\n- ".join([str(_("Resolved:")), *(alert.text for alert in resolved)]))
    parts.append(str(_("What to do is described in the operations manual (docs/en/operations.md).")))
    try:
        send_mail(f"[{settings.PRACTICE_NAME}] {title}", "\n\n".join(parts), None, [settings.ALERT_EMAIL])
    except Exception as error:
        # Not stored as sent: the next check tries again.
        jobs.record_error(jobs.MAIL, error)
        logger.error("alert e-mail not sent: %s", type(error).__name__)
        return
    jobs.record_success(jobs.MAIL)
    with transaction.atomic():
        SystemAlert.objects.filter(pk__in=[alert.pk for alert in resolved]).delete()
        for problem in new:
            SystemAlert.objects.update_or_create(code=problem.code, defaults={"text": problem.text})
