"""Periodic jobs of the server scheduler."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from notifications import scheduler
from notifications.scheduler import Job

BERLIN = ZoneInfo("Europe/Berlin")


def at(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=BERLIN)


def names(jobs):
    return [job.name for job in jobs]


def test_reminders_due_every_15_minutes():
    start = at(2027, 1, 11, 9)
    runs = {"reminders": start}
    assert "reminders" not in names(scheduler.due_jobs(start + timedelta(minutes=14), runs))
    assert "reminders" in names(scheduler.due_jobs(start + timedelta(minutes=15), runs))
    assert "reminders" in names(scheduler.due_jobs(start, {}))


def test_daily_job_runs_once_per_day_in_berlin_time():
    job = Job("daily", "x", daily_at=time(3, 0))
    assert not scheduler.is_due(job, at(2027, 1, 11, 2, 59), None)
    assert scheduler.is_due(job, at(2027, 1, 11, 3, 0), None)
    assert not scheduler.is_due(job, at(2027, 1, 11, 23, 0), at(2027, 1, 11, 3, 0))
    assert scheduler.is_due(job, at(2027, 1, 12, 3, 1), at(2027, 1, 11, 3, 0))


def test_daily_job_on_daylight_saving_change():
    job = Job("daily", "x", daily_at=time(3, 0))
    # 2027-03-28: clocks jump from 02:00 to 03:00 local time.
    assert scheduler.is_due(job, at(2027, 3, 28, 3, 5), at(2027, 3, 27, 3, 0))
    assert not scheduler.is_due(job, at(2027, 3, 28, 4, 0), at(2027, 3, 28, 3, 5))
    # 2027-10-31: 03:00 summer time becomes 02:00 again; still one run that day.
    assert not scheduler.is_due(job, at(2027, 10, 31, 3, 30), at(2027, 10, 31, 3, 0))


@pytest.mark.django_db
def test_failed_job_does_not_stop_others(monkeypatch):
    called = []

    def fake_call(command):
        called.append(command)
        if command == "broken":
            raise RuntimeError("boom")

    monkeypatch.setattr(scheduler, "call_command", fake_call)
    jobs = [Job("a", "broken", every=timedelta(minutes=1)), Job("b", "fine", every=timedelta(minutes=1))]
    runs: dict = {}
    scheduler.run_due(at(2027, 1, 11, 9), runs, jobs)
    assert called == ["broken", "fine"]
    assert set(runs) == {"a", "b"}


@pytest.mark.django_db
def test_all_job_commands_exist():
    from django.core.management import get_commands

    assert {job.command for job in scheduler.JOBS} <= set(get_commands())
