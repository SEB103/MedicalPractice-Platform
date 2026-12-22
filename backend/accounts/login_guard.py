"""Limits on failed logins for the website API and the practice admin.

A lock applies to the pair (account, client IP), so someone who knows the doctor's e-mail cannot
lock her out of the practice computer; many failures from one IP lock that IP. The typed e-mail
is stored only as a keyed hash. Behind a reverse proxy set ``TRUSTED_PROXY_COUNT`` so the real
client address is read from ``X-Forwarded-For``.
"""

import hashlib
import hmac
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import LoginAttempt


def _now():
    return timezone.now()


def identifier_hash(identifier: str) -> str:
    normalized = (identifier or "").strip().lower().encode()
    return hmac.new(settings.SECRET_KEY.encode(), normalized, hashlib.sha256).hexdigest()


def client_ip(request) -> str | None:
    if request is None:
        return None
    remote = request.META.get("REMOTE_ADDR") or None
    proxies = getattr(settings, "TRUSTED_PROXY_COUNT", 0)
    if proxies <= 0:
        return remote
    forwarded = [part.strip() for part in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")]
    forwarded = [part for part in forwarded if part]
    if len(forwarded) < proxies:
        return remote
    return forwarded[-proxies]


def channel_for(request) -> str:
    path = getattr(request, "path", "") or ""
    return LoginAttempt.Channel.API if path.startswith("/api/") else LoginAttempt.Channel.ADMIN


def is_locked(identifier: str, ip: str | None) -> bool:
    since = _now() - timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
    failures = LoginAttempt.objects.filter(created_at__gte=since, succeeded=False)
    if ip and failures.filter(ip=ip).count() >= settings.LOGIN_LOCK_IP_FAILURES:
        return True
    pair = failures.filter(identifier_hash=identifier_hash(identifier), ip=ip)
    return pair.count() >= settings.LOGIN_LOCK_FAILURES


def record_attempt(request, identifier: str, *, user=None, succeeded: bool) -> None:
    LoginAttempt.objects.create(
        created_at=_now(),
        identifier_hash=identifier_hash(identifier),
        ip=client_ip(request),
        user=user,
        succeeded=succeeded,
        channel=channel_for(request),
    )


def purge_old_attempts() -> int:
    cutoff = _now() - timedelta(days=settings.LOGIN_ATTEMPT_RETENTION_DAYS)
    deleted, _ = LoginAttempt.objects.filter(created_at__lt=cutoff).delete()
    return deleted
