"""System status: job results, problems, alert e-mails, readiness endpoint and admin panel."""

import json
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.management import call_command
from django.db import OperationalError
from django.urls import reverse
from django.utils import timezone

from accounts.mail import send_account_mail
from accounts.roles import EMPFANG, PRAXISLEITUNG
from notifications import scheduler
from notifications.scheduler import Job
from operations import jobs, status
from operations.models import JobRun, SystemAlert

pytestmark = pytest.mark.django_db
TECHNICIAN = "technik@example.invalid"


def codes(now=None):
    return [problem.code for problem in status.problems(now)]


def run_at(name, *, success=None, error=None, created=None):
    """Store a job result with the given ages (timedelta before now)."""
    now = timezone.now()
    JobRun.objects.update_or_create(
        name=name,
        defaults={
            "created_at": now - (created or timedelta()),
            "last_success_at": now - success if success is not None else None,
            "last_error_at": now - error if error is not None else None,
        },
    )


@pytest.fixture
def running(settings, tmp_path):
    """A healthy server: the scheduler is alive and every job has just run."""
    settings.BACKUP_STATUS_FILE = str(tmp_path / "no-status-yet.json")
    scheduler.register_jobs()
    JobRun.objects.update(last_success_at=timezone.now())
    jobs.record_success(jobs.SCHEDULER)


def test_healthy_server_has_no_problems(running):
    assert codes() == []


def test_old_backup_is_a_problem(running):
    run_at(jobs.BACKUP, success=timedelta(hours=25))
    assert codes() == []
    run_at(jobs.BACKUP, success=timedelta(hours=27))
    assert codes() == ["backup"]


def test_failed_backup_is_a_problem_until_the_next_success(running):
    run_at(jobs.BACKUP, success=timedelta(hours=5), error=timedelta(hours=1))
    assert codes() == ["backup"]
    run_at(jobs.BACKUP, success=timedelta(minutes=5), error=timedelta(hours=1))
    assert codes() == []


def test_missing_first_backup_is_a_problem_after_26_hours(running):
    run_at(jobs.BACKUP, created=timedelta(hours=2))
    assert codes() == []
    run_at(jobs.BACKUP, created=timedelta(hours=27))
    assert codes() == ["backup"]


def test_backup_status_file_is_read(running, settings, tmp_path):
    settings.BACKUP_STATUS_FILE = str(tmp_path / "status.json")
    now = timezone.now().replace(microsecond=0)
    error = now - timedelta(minutes=10)
    (tmp_path / "status.json").write_text(json.dumps({"last_success": None, "last_error": f"{error:%FT%TZ}"}))
    status.read_backup_status()
    run = JobRun.objects.get(name=jobs.BACKUP)
    assert (run.last_success_at, run.last_error_at) == (None, error)
    assert codes() == ["backup"]


def test_offsite_copy_is_checked_only_when_configured(running, settings, tmp_path):
    settings.OFFSITE_STATUS_FILE = str(tmp_path / "offsite.json")
    now = timezone.now().replace(microsecond=0)
    old = now - timedelta(hours=27)
    (tmp_path / "offsite.json").write_text(json.dumps({"last_success": f"{old:%FT%TZ}", "last_error": None}))
    status.read_backup_status()
    assert codes() == ["offsite"]
    settings.OFFSITE_STATUS_FILE = ""
    status.read_backup_status()
    assert codes() == []


def test_offsite_copy_that_never_started_is_reported(running, settings, tmp_path):
    settings.OFFSITE_STATUS_FILE = str(tmp_path / "missing.json")
    status.read_backup_status()
    assert codes() == []
    JobRun.objects.filter(name=jobs.OFFSITE).update(created_at=timezone.now() - timedelta(hours=27))
    assert codes() == ["offsite"]


@pytest.mark.parametrize("content", [None, "", "{not json", '{"last_success": 5}', "[]"])
def test_unreadable_backup_status_does_not_stop_the_check(running, settings, tmp_path, content):
    settings.BACKUP_STATUS_FILE = str(tmp_path / "status.json")
    if content is not None:
        (tmp_path / "status.json").write_text(content)
    success = timedelta(hours=27)
    run_at(jobs.BACKUP, success=success)
    status.read_backup_status()
    assert codes() == ["backup"]  # the last known backup keeps ageing


def test_failed_job_is_recorded_and_others_run(monkeypatch):
    def fake_call(command):
        if command == "broken":
            raise RuntimeError("Max Mustermann")

    monkeypatch.setattr(scheduler, "call_command", fake_call)
    every = timedelta(minutes=1)
    scheduler.run_due(timezone.now(), {}, [Job("a", "broken", every=every), Job("b", "fine", every=every)])
    failed, fine = JobRun.objects.get(name="a"), JobRun.objects.get(name="b")
    assert failed.last_success_at is None and failed.last_error_at is not None
    assert failed.last_error == "RuntimeError"  # never the message: it may contain personal data
    assert fine.last_success_at is not None and fine.last_error_at is None


def test_job_overdue_after_two_intervals(running):
    run_at("reminders", success=timedelta(minutes=29))
    run_at("login-attempts", success=timedelta(hours=47))
    assert codes() == []
    run_at("reminders", success=timedelta(minutes=31))
    run_at("login-attempts", success=timedelta(hours=49))
    assert codes() == ["job:reminders", "job:login-attempts"]


def test_silent_scheduler_is_the_only_problem_reported_for_its_jobs(running, settings):
    JobRun.objects.update(last_success_at=timezone.now() - timedelta(days=9))
    assert codes() == ["scheduler"]
    JobRun.objects.all().delete()
    assert codes() == ["scheduler"]
    settings.DEBUG = True  # local development runs without a scheduler
    assert codes() == []


def test_mail_failure_and_recovery_are_recorded(running, monkeypatch, django_capture_on_commit_callbacks):
    def send():
        with django_capture_on_commit_callbacks(execute=True):
            send_account_mail("max@example.invalid", "password_changed")

    def refuse(*args, **kwargs):
        raise ConnectionRefusedError

    with monkeypatch.context() as patch:
        patch.setattr("accounts.mail.send_mail", refuse)
        send()
    assert codes() == ["mail"]
    send()
    assert codes() == []


def test_one_refused_address_is_not_a_system_problem(running):
    from smtplib import SMTPRecipientsRefused

    jobs.record_mail_error(SMTPRecipientsRefused({"max@example.invalid": (550, b"unknown")}))
    assert codes() == []


def test_alert_sent_once_per_problem(running, settings):
    settings.ALERT_EMAIL = TECHNICIAN
    run_at(jobs.BACKUP, success=timedelta(hours=27))
    call_command("check_system")
    call_command("check_system")
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [TECHNICIAN]
    assert "Datensicherung" in mail.outbox[0].body

    jobs.record_success(jobs.BACKUP)
    call_command("check_system")
    call_command("check_system")
    assert len(mail.outbox) == 2
    assert "behoben" in mail.outbox[1].subject.lower()
    assert not SystemAlert.objects.exists()


def test_alert_is_repeated_until_it_was_sent(running, settings, monkeypatch):
    settings.ALERT_EMAIL = TECHNICIAN
    run_at(jobs.BACKUP, success=timedelta(hours=27))

    def refuse(*args, **kwargs):
        raise ConnectionRefusedError

    with monkeypatch.context() as patch:
        patch.setattr("operations.status.send_mail", refuse)
        call_command("check_system")
    assert not SystemAlert.objects.exists()
    call_command("check_system")
    assert len(mail.outbox) == 1


def test_no_alert_without_address(running, settings):
    settings.ALERT_EMAIL = ""
    run_at(jobs.BACKUP, success=timedelta(hours=27))
    call_command("check_system")
    assert mail.outbox == []


def test_ready_is_503_when_scheduler_silent(client):
    url = reverse("api-ready")
    assert client.get(url).status_code == 503
    run_at(jobs.SCHEDULER, success=timedelta(minutes=4))
    response = client.get(url)
    assert (response.status_code, response.json()) == (200, {"status": "ok"})
    run_at(jobs.SCHEDULER, success=timedelta(minutes=6))
    response = client.get(url)
    assert (response.status_code, response.json()) == (503, {"status": "unavailable"})


def test_ready_is_503_without_database(client, monkeypatch):
    def broken(*args, **kwargs):
        raise OperationalError("connection to server at 10.0.0.1 failed")

    monkeypatch.setattr(status, "scheduler_alive", broken)
    response = client.get(reverse("api-ready"))
    assert (response.status_code, response.json()) == (503, {"status": "unavailable"})


def _panel(client, group):
    user = get_user_model().objects.create_user(f"{group.lower()}@example.invalid", "Fictional-Pass-2026!")
    user.groups.add(Group.objects.get(name=group))
    client.force_login(user)
    return 'data-testid="system-status"' in client.get(reverse("wagtailadmin_home")).content.decode()


def test_praxisleitung_sees_panel_only_with_problems(client, running):
    assert not _panel(client, PRAXISLEITUNG)
    get_user_model().objects.all().delete()
    run_at(jobs.BACKUP, success=timedelta(hours=27))
    assert _panel(client, PRAXISLEITUNG)


def test_reception_does_not_see_panel(client, running):
    run_at(jobs.BACKUP, success=timedelta(hours=27))
    assert not _panel(client, EMPFANG)
