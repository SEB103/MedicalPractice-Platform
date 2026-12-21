from django.conf import settings
from django.db import models


class NewsSeen(models.Model):
    """When a staff member last opened the admin "Neuigkeiten" list."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    seen_at = models.DateTimeField()

    def __str__(self) -> str:
        return f"Neuigkeiten gesehen #{self.user_id}"
