from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """One-time e-mail confirmation link; valid for ``PASSWORD_RESET_TIMEOUT`` (Django default: 3 days).

    The hash includes ``email_verified_at``, so a link stops working once the address is confirmed.
    """

    key_salt = "accounts.tokens.EmailVerificationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{user.email}{user.email_verified_at}{timestamp}"


email_verification_token = EmailVerificationTokenGenerator()
