"""State of the server: results of periodic jobs and alerts already sent. No personal data."""

from django.db import models
from django.utils import timezone


class JobRun(models.Model):
    """Last success and last error of a job, the backup, outgoing e-mail or the scheduler itself."""

    name = models.CharField(max_length=60, unique=True)
    created_at = models.DateTimeField(default=timezone.now)  # a job that never ran counts from here
    last_success_at = models.DateTimeField(null=True, blank=True)
    last_error_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=100, blank=True)  # type of the error, never its message

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return self.name

    @property
    def failing(self) -> bool:
        return self.last_error_at is not None and (
            self.last_success_at is None or self.last_error_at > self.last_success_at
        )


class SystemAlert(models.Model):
    """A problem the technical administrator was told about; deleted when it is resolved."""

    code = models.CharField(max_length=80, unique=True)
    text = models.TextField()
    opened_at = models.DateTimeField(default=timezone.now)

    class Meta:
        default_permissions = ()

    def __str__(self) -> str:
        return self.code
