import pytest


@pytest.fixture(autouse=True)
def _staff_2fa(request, settings):
    """Two-factor login is tested in test_two_factor.py; other tests log staff in with the password
    (or force_login) only. Mark a test with ``@pytest.mark.two_factor`` to keep 2FA switched on."""
    settings.STAFF_2FA_REQUIRED = request.node.get_closest_marker("two_factor") is not None


@pytest.fixture(autouse=True)
def _memory_cache(settings):
    """The server keeps its cache in the database; tests without database access need their own."""
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
