"""Deletion of website registrations that never became patients of the practice.

Only ``source=website`` records without approval and without appointments are touched; practice-
created and approved patients (treatment documentation, § 630f BGB) are never deleted here.
The periods are named in the Datenschutzerklärung (``cms.legal_templates``).
"""

from dataclasses import dataclass
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import Patient

UNCONFIRMED_DAYS = 30
UNAPPROVED_DAYS = 183


@dataclass
class PurgeRun:
    unconfirmed: int = 0
    unapproved: int = 0


def _candidates():
    return Patient.objects.filter(
        source=Patient.Source.WEBSITE,
        approved_at__isnull=True,
        status__in=(Patient.Status.PENDING, Patient.Status.REJECTED),
        appointments__isnull=True,
    )


def stale_registrations(now=None) -> tuple[list[Patient], list[Patient]]:
    """(unconfirmed e-mail older than 30 days, unapproved/rejected older than 183 days)."""
    now = now or timezone.now()
    unconfirmed = list(
        _candidates().filter(
            user__isnull=False,
            user__email_verified_at__isnull=True,
            user__date_joined__lt=now - timedelta(days=UNCONFIRMED_DAYS),
        )
    )
    seen = {p.pk for p in unconfirmed}
    unapproved = [
        p
        for p in _candidates().filter(created_at__lt=now - timedelta(days=UNAPPROVED_DAYS))
        if p.pk not in seen
    ]
    return unconfirmed, unapproved


@transaction.atomic
def purge_stale_registrations(*, now=None, dry_run: bool = False) -> PurgeRun:
    unconfirmed, unapproved = stale_registrations(now)
    run = PurgeRun(unconfirmed=len(unconfirmed), unapproved=len(unapproved))
    if dry_run:
        return run
    user_ids = [p.user_id for p in unconfirmed + unapproved if p.user_id]
    Patient.objects.filter(pk__in=[p.pk for p in unconfirmed + unapproved]).delete()
    get_user_model().objects.filter(pk__in=user_ids, is_staff=False).delete()
    return run
