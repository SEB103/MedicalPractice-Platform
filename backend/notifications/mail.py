"""Which mailbox sends the e-mails: the one entered in the admin or the one of the server (ADR 0008)."""

from email.utils import formataddr

from django.conf import settings
from django.core.mail import get_connection
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.backends.smtp import EmailBackend as SmtpBackend

TIMEOUT = 10  # staff actions send e-mails directly: never hang on an unreachable server


class PracticeEmailBackend(BaseEmailBackend):
    """Every e-mail of the project goes through here (``EMAIL_BACKEND``)."""

    def send_messages(self, email_messages):
        from .models import MessageSettings

        mailbox = MessageSettings.load()
        if mailbox.provider == MessageSettings.Provider.SERVER:
            connection = get_connection(settings.SERVER_EMAIL_BACKEND, fail_silently=self.fail_silently)
            return connection.send_messages(email_messages)
        host, port, use_ssl = mailbox.server()
        connection = SmtpBackend(
            host=host,
            port=port,
            username=mailbox.username or mailbox.from_address,
            password=mailbox.password(),
            use_tls=not use_ssl,
            use_ssl=use_ssl,
            timeout=TIMEOUT,
            fail_silently=self.fail_silently,
        )
        for message in email_messages:
            if message.from_email == settings.DEFAULT_FROM_EMAIL:
                message.from_email = formataddr((settings.PRACTICE_NAME, mailbox.from_address))
        return connection.send_messages(email_messages)
