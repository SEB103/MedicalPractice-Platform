"""Periodic jobs for the server (container "scheduler" in deployment/compose.prod.yml).

A small loop instead of cron: one process, logs to stdout, no extra packages. Jobs are idempotent,
so running a daily job again after a restart on the same day does no harm.
"""

import logging
import time as clock
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.core.management import call_command
from django.db import close_old_connections
from django.utils import timezone

from operations.jobs import SCHEDULER, record_error, record_success
from operations.models import JobRun

logger = logging.getLogger("scheduler")


@dataclass(frozen=True)
class Job:
    name: str
    command: str
    every: timedelta | None = None
    daily_at: time | None = None  # local time (Europe/Berlin)


JOBS: list[Job] = [
    Job("reminders", "send_appointment_reminders", every=timedelta(minutes=15)),
    Job("waitlist", "notify_waitlist", every=timedelta(minutes=15)),
    Job("stale-registrations", "purge_stale_registrations", daily_at=time(3, 0)),
    Job("login-attempts", "purge_login_attempts", daily_at=time(3, 10)),
    Job("expired-cache", "purge_expired_cache", daily_at=time(3, 15)),
    Job("old-appointments", "purge_old_appointments", daily_at=time(3, 20)),
    Job("old-waitlist", "purge_waitlist", daily_at=time(3, 25)),
    Job("old-messages", "purge_contact_messages", daily_at=time(3, 30)),
    Job("old-calls", "purge_calls", daily_at=time(3, 35)),
    # Last, so that it sees the results of the jobs above.
    Job("system-check", "check_system", every=timedelta(hours=1)),
]


def is_due(job: Job, now: datetime, last_run: datetime | None) -> bool:
    if job.every is not None:
        return last_run is None or now - last_run >= job.every
    local_now = timezone.localtime(now)
    if local_now.time() < job.daily_at:
        return False
    return last_run is None or timezone.localtime(last_run).date() < local_now.date()


def due_jobs(now: datetime, last_runs: dict[str, datetime], jobs: list[Job] = JOBS) -> list[Job]:
    return [job for job in jobs if is_due(job, now, last_runs.get(job.name))]


def run_due(now: datetime, last_runs: dict[str, datetime], jobs: list[Job] = JOBS) -> None:
    """Run every due job; a failing job is logged and does not stop the others."""
    for job in due_jobs(now, last_runs, jobs):
        last_runs[job.name] = now
        try:
            call_command(job.command)
            logger.info("job %s done", job.name)
            record_success(job.name)
        except Exception as error:
            logger.exception("job %s failed", job.name)
            record_error(job.name, error)


def register_jobs() -> None:
    """A job that never succeeds is overdue counted from the first start of the scheduler."""
    for job in JOBS:
        JobRun.objects.get_or_create(name=job.name)


def tick(last_runs: dict[str, datetime]) -> None:
    close_old_connections()  # otherwise a restart of PostgreSQL would break every later job
    record_success(SCHEDULER)
    run_due(timezone.now(), last_runs)


def run_forever(interval_seconds: int = 60) -> None:
    last_runs: dict[str, datetime] = {}
    logger.info("scheduler started with %d jobs", len(JOBS))
    register_jobs()
    while True:
        tick(last_runs)
        clock.sleep(interval_seconds)
