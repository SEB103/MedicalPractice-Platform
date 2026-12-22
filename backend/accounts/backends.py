"""Authentication backend that refuses logins while an attempt limit is active."""

from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.core.exceptions import PermissionDenied
from django.dispatch import receiver

from . import login_guard


class ThrottledModelBackend(ModelBackend):
    """``ModelBackend`` plus attempt limits. Raising ``PermissionDenied`` stops Django's
    backend chain and sends ``user_login_failed``, so a locked login looks like a wrong password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        identifier = username if username is not None else kwargs.get(self._username_field(), "")
        if login_guard.is_locked(identifier or "", login_guard.client_ip(request)):
            raise PermissionDenied
        return super().authenticate(request, username=username, password=password, **kwargs)

    @staticmethod
    def _username_field():
        from django.contrib.auth import get_user_model

        return get_user_model().USERNAME_FIELD


@receiver(user_login_failed)
def _record_failure(sender, credentials, request=None, **kwargs):
    identifier = credentials.get("username") or credentials.get("email") or ""
    login_guard.record_attempt(request, identifier, succeeded=False)


@receiver(user_logged_in)
def _record_success(sender, request, user, **kwargs):
    login_guard.record_attempt(request, user.get_username(), user=user, succeeded=True)
