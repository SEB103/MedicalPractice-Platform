from django.apps import AppConfig
from django.db.models.signals import post_migrate
from django.utils.translation import gettext_lazy as _


class TextsConfig(AppConfig):
    name = "texts"
    verbose_name = _("Texts")
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from .catalog import sync_after_migrate

        post_migrate.connect(sync_after_migrate, sender=self)
