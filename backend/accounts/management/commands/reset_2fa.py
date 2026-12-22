from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from wagtail.log_actions import log

from accounts import two_factor


class Command(BaseCommand):
    help = "Remove the authenticator app and backup codes of a staff account (e.g. after a lost phone)."

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, *args, email, **options):
        user = get_user_model().objects.filter(email__iexact=email.strip()).first()
        if user is None:
            raise CommandError(f"No account with e-mail {email}.")
        two_factor.reset_devices(user)
        log(instance=user, action="accounts.2fa_reset", user=None)
        self.stdout.write(f"Two-factor login of {user.email} reset; it will be set up again at the next login.")
