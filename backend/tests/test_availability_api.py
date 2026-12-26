"""Public availability endpoint: cost, limits and input checks. All data is fictional."""

import importlib
from datetime import time, timedelta

import pytest
from django.core.cache import caches
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from appointments import services as booking
from appointments.availability import ScheduleData, available_slots, local_dt
from patients import services as patients
from practice.models import Closure, ScheduleSettings, Service, SpecialHours, WeeklyWindow

pytestmark = pytest.mark.django_db
URL = "api-availability"
MAX_QUERIES = 12


@pytest.fixture(autouse=True)
def _clear_throttle_state():
    caches["default"].clear()


@pytest.fixture
def service():
    for weekday in range(7):
        WeeklyWindow.objects.create(weekday=weekday, start=time(9), end=time(12))
    return Service.objects.create(title="Beratung", duration_minutes=30)


def get(**params):
    return APIClient().get(reverse(URL), params)


def count_queries(**params) -> int:
    with CaptureQueriesContext(connection) as queries:
        assert get(**params).status_code == 200
    return len(queries)


def test_query_count_does_not_grow_with_range(service):
    today = timezone.localdate()
    ScheduleSettings.load()  # the very first access creates the settings row
    week = count_queries(service=service.pk, to=str(today + timedelta(days=7)))
    all_days = count_queries(service=service.pk, to=str(today + timedelta(days=90)))
    assert week == all_days <= MAX_QUERIES


def test_old_from_date_is_clamped(service):
    tomorrow = timezone.localdate() + timedelta(days=1)
    response = get(service=service.pk, **{"from": "2000-01-01"})
    assert response.json()["days"][0]["date"] == str(tomorrow)
    assert count_queries(service=service.pk, **{"from": "2000-01-01"}) <= MAX_QUERIES
    assert get(service=service.pk, **{"from": "9999-12-31"}).json()["days"] == []
    assert get(service=service.pk, to="0001-01-01").json()["days"] == []


@pytest.mark.parametrize("params", [{"service": "abc"}, {"service": ""}, {}, {"service": "1.5"}])
def test_invalid_service_is_400(params):
    assert get(**params).status_code == 400


@pytest.mark.parametrize("number", ["999999", "9" * 30])
def test_unknown_service_is_404(number):
    assert get(service=number).status_code == 404


def test_availability_is_throttled(service, monkeypatch):
    from rest_framework.throttling import ScopedRateThrottle

    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "availability", "2/min")
    assert [get(service=service.pk).status_code for _ in range(3)] == [200, 200, 429]


def test_one_load_gives_the_same_days_as_single_queries(service):
    """Closure beats special hours, special hours beat weekly hours, appointments block their time."""
    first = timezone.localdate() + timedelta(days=5)
    closed, special = first + timedelta(days=1), first + timedelta(days=2)
    Closure.objects.create(start_date=closed, end_date=closed)
    SpecialHours.objects.create(date=closed, start=time(9), end=time(10))
    SpecialHours.objects.create(date=special, start=time(14), end=time(15))
    patient = patients.create_by_staff(by=None, first_name="Max", last_name="Mustermann", birth_date="1980-05-17")
    booking.book_by_staff(patient, service, local_dt(first, time(9)), by=None)

    data = ScheduleData.load(first, special)
    days = {str(day): available_slots(service, day, data=data) for day in (first, closed, special)}

    assert [s.strftime("%H:%M") for s in days[str(first)]][0] == "09:45"
    assert days[str(closed)] == []
    assert [s.strftime("%H:%M") for s in days[str(special)]] == ["14:00", "14:15", "14:30"]
    body = {day["date"]: len(day["slots"]) for day in get(service=service.pk).json()["days"]}
    assert all(body.get(day, 0) == len(slots) for day, slots in days.items())


def test_production_cache_is_shared(settings):
    """All gunicorn processes must count requests together: the counters are in the database."""
    production = importlib.import_module("config.settings").CACHES["default"]
    assert production["BACKEND"] == "django.core.cache.backends.db.DatabaseCache"
    settings.CACHES = {"default": production}
    caches["default"].set("throttle_test", [1.0], 60)
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT count(*) FROM "{production["LOCATION"]}"')
        assert cursor.fetchone()[0] == 1


def test_expired_counters_are_purged(settings):
    """The counters contain IP addresses: they must not stay in the database (or its backups)."""
    settings.CACHES = {"default": importlib.import_module("config.settings").CACHES["default"]}
    cache = caches["default"]
    cache.set("expired", 1, 60)
    cache.set("fresh", 1, 3600 * 24)
    table = settings.CACHES["default"]["LOCATION"]
    with connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE \"{table}\" SET expires = now() - interval '1 hour' WHERE cache_key LIKE %s", ["%expired"]
        )
        call_command("purge_expired_cache")
        cursor.execute(f'SELECT cache_key FROM "{table}"')
        assert [key for (key,) in cursor.fetchall()] == [":1:fresh"]
