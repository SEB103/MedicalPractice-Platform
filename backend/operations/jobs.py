"""Record results in ``JobRun``. Recording never breaks the work it describes."""

import logging
from smtplib import SMTPRecipientsRefused

from django.db import DatabaseError, transaction
from django.utils import timezone

from .models import JobRun

logger = logging.getLogger(__name__)

SCHEDULER, BACKUP, OFFSITE, MAIL = "scheduler", "backup", "offsite", "mail"


def _record(name: str, **values) -> None:
    try:
        with transaction.atomic():
            JobRun.objects.update_or_create(name=name, defaults=values)
    except DatabaseError as error:
        logger.error("result of %s not recorded: %s", name, type(error).__name__)


def record_success(name: str) -> None:
    _record(name, last_success_at=timezone.now())


def record_error(name: str, error: Exception) -> None:
    _record(name, last_error_at=timezone.now(), last_error=type(error).__name__)


def record_mail_error(error: Exception) -> None:
    """A single refused address is the patient's typo, not a failure of the mail server."""
    if not isinstance(error, SMTPRecipientsRefused):
        record_error(MAIL, error)
