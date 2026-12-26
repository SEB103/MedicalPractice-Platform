from datetime import timedelta

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core import signing
from django.utils.crypto import constant_time_compare, salted_hmac


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """One-time e-mail confirmation link; valid for ``PASSWORD_RESET_TIMEOUT`` (Django default: 3 days).

    The hash includes ``email_verified_at``, so a link stops working once the address is confirmed.
    """

    key_salt = "accounts.tokens.EmailVerificationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{user.email}{user.email_verified_at}{timestamp}"


email_verification_token = EmailVerificationTokenGenerator()

EMAIL_CHANGE_SALT = "accounts.tokens.email_change"
EMAIL_CHANGE_VALID_FOR = timedelta(hours=24)


def _account_state(user) -> str:
    """Changes with the address, its confirmation and the password: each makes older links invalid."""
    value = f"{user.pk}|{user.email}|{user.email_verified_at}|{user.password}"
    return salted_hmac(EMAIL_CHANGE_SALT, value, algorithm="sha256").hexdigest()[:32]


def make_email_change_token(user, new_email: str) -> str:
    """One-time link for ``new_email``; it is only ever sent to that address, no table is needed."""
    data = {"u": user.pk, "e": new_email, "s": _account_state(user)}
    return signing.TimestampSigner(salt=EMAIL_CHANGE_SALT).sign_object(data)


def read_email_change_token(token: str) -> dict:
    """The signed content; raises ``signing.BadSignature`` for a changed or expired link."""
    return signing.TimestampSigner(salt=EMAIL_CHANGE_SALT).unsign_object(token, max_age=EMAIL_CHANGE_VALID_FOR)


def email_change_token_matches(user, data: dict) -> bool:
    return constant_time_compare(_account_state(user), data["s"])
