from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel
from wagtail.contrib.settings.models import BaseGenericSetting, register_setting
from wagtail.fields import StreamField

from cms.blocks import SectionBlock
from cms.panels import language_tabs

from .holidays import FederalState


def check_order(start, end, message) -> None:
    """Reject an end before the start; an unreadable value already has its own message at the field."""
    if start is not None and end is not None and end <= start:
        raise ValidationError(message)


class Service(models.Model):
    """Appointment type offered by the practice (e.g. "Erstgespräch")."""

    title = models.CharField(_("Label"), max_length=120)
    description = models.TextField(_("Description"), blank=True)
    icon = models.CharField(_("Icon (Material Icons)"), max_length=60, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(
        _("Duration (minutes)"), default=30, help_text=_("How long the appointment blocks the calendar.")
    )
    is_active = models.BooleanField(
        _("Bookable"), default=True, help_text=_("Only bookable appointment types appear on the website.")
    )
    sort_order = models.PositiveSmallIntegerField(_("Order"), default=0)
    introduction = models.TextField(_("Detail page: introduction"), blank=True)
    sections = StreamField([("section", SectionBlock())], blank=True, verbose_name=_("Detail page: sections"))
    preparation = models.TextField(_("Detail page: preparation (one hint per line)"), blank=True)
    title_en = models.CharField(_("Label"), max_length=120, blank=True)
    description_en = models.TextField(_("Description"), blank=True)
    introduction_en = models.TextField(_("Detail page: introduction"), blank=True)
    sections_en = StreamField([("section", SectionBlock())], blank=True, verbose_name=_("Detail page: sections"))
    preparation_en = models.TextField(_("Detail page: preparation (one hint per line)"), blank=True)

    edit_handler = language_tabs(
        [
            FieldPanel("title"),
            FieldPanel("description"),
            FieldPanel("introduction"),
            FieldPanel("sections"),
            FieldPanel("preparation"),
        ],
        [
            FieldPanel("title_en"),
            FieldPanel("description_en"),
            FieldPanel("introduction_en"),
            FieldPanel("sections_en"),
            FieldPanel("preparation_en"),
        ],
        [FieldPanel("icon"), FieldPanel("duration_minutes"), FieldPanel("is_active"), FieldPanel("sort_order")],
    )

    class Meta:
        verbose_name = _("Appointment type")
        verbose_name_plural = _("Appointment types")
        ordering = ["sort_order", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_minutes__gte=5, duration_minutes__lte=240),
                name="practice_service_duration_range",
            )
        ]

    def __str__(self):
        return self.title


class WeeklyWindow(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, _("Monday")
        TUESDAY = 1, _("Tuesday")
        WEDNESDAY = 2, _("Wednesday")
        THURSDAY = 3, _("Thursday")
        FRIDAY = 4, _("Friday")
        SATURDAY = 5, _("Saturday")
        SUNDAY = 6, _("Sunday")

    weekday = models.PositiveSmallIntegerField(_("Weekday"), choices=Weekday.choices)
    start = models.TimeField(_("Start"))
    end = models.TimeField(_("End"))

    class Meta:
        verbose_name = _("Consultation time")
        verbose_name_plural = _("Consultation times")
        ordering = ["weekday", "start"]

    def clean(self):
        check_order(self.start, self.end, _("The end must be after the start."))

    def __str__(self):
        return f"{self.get_weekday_display()} {self.start:%H:%M}–{self.end:%H:%M}"


class Closure(models.Model):
    """Closed day(s): holidays, vacation, absences. ``reason`` is public, ``internal_note`` never leaves the admin."""

    start_date = models.DateField(_("From"))
    end_date = models.DateField(_("Until"))
    reason = models.CharField(
        _("Text for the website"),
        max_length=120,
        blank=True,
        help_text=_("Visible to every visitor, e.g. “Practice holiday”. Leave empty to show only the dates."),
    )
    internal_note = models.CharField(
        _("Internal note"), max_length=120, blank=True, help_text=_("Only visible to the practice team.")
    )

    class Meta:
        verbose_name = _("Closure")
        verbose_name_plural = _("Closures")
        ordering = ["start_date"]

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError(_("The end date must not be before the start date."))

    def __str__(self):
        return f"{self.start_date}–{self.end_date} {self.internal_note or self.reason}".strip()


class SpecialHours(models.Model):
    """Consultation window on one date; all windows of that date replace the weekly hours."""

    date = models.DateField(_("Date"))
    start = models.TimeField(_("Start"))
    end = models.TimeField(_("End"))

    class Meta:
        verbose_name = _("Special consultation time")
        verbose_name_plural = _("Special consultation times")
        ordering = ["date", "start"]

    def clean(self):
        check_order(self.start, self.end, _("The end must be after the start."))

    def __str__(self):
        return f"{self.date} {self.start:%H:%M}–{self.end:%H:%M}"


class RecurringBlock(models.Model):
    """Time without online booking every week or every two weeks, e.g. a team meeting.

    A rule, not calendar entries: it only removes free times; staff can still book by hand.
    ``note`` never leaves the admin.
    """

    class Every(models.IntegerChoices):
        WEEK = 1, _("every week")
        TWO_WEEKS = 2, _("every two weeks")

    weekday = models.PositiveSmallIntegerField(_("Weekday"), choices=WeeklyWindow.Weekday.choices)
    start = models.TimeField(_("Start"))
    end = models.TimeField(_("End"))
    every_weeks = models.PositiveSmallIntegerField(_("Repeats"), choices=Every.choices, default=Every.WEEK)
    valid_from = models.DateField(
        _("Valid from"),
        default=timezone.localdate,
        help_text=_("“Every two weeks” counts from the first matching weekday on or after this date."),
    )
    valid_until = models.DateField(_("Valid until"), null=True, blank=True, help_text=_("Leave empty for no end."))
    note = models.CharField(
        _("Internal note"), max_length=120, blank=True, help_text=_("Only visible to the practice team.")
    )

    class Meta:
        verbose_name = _("Recurring block")
        verbose_name_plural = _("Recurring blocks")
        ordering = ["weekday", "start"]

    def clean(self):
        check_order(self.start, self.end, _("The end must be after the start."))
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValidationError(_("The end date must not be before the start date."))

    def applies_on(self, day: date) -> bool:
        first = self.valid_from + timedelta(days=(self.weekday - self.valid_from.weekday()) % 7)
        if day < first or (self.valid_until and day > self.valid_until):
            return False
        return (day - first).days % (7 * self.every_weeks) == 0

    def __str__(self):
        return f"{self.get_weekday_display()} {self.start:%H:%M}–{self.end:%H:%M} {self.note}".strip()


@register_setting(icon="date")
class ScheduleSettings(BaseGenericSetting):
    federal_state = models.CharField(
        _("Public holidays of"),
        max_length=2,
        choices=FederalState.choices,
        blank=True,
        help_text=_(
            "No online booking on the public holidays of this federal state. Special consultation times open "
            "a holiday. Enter holidays of single municipalities as a closure. Empty = holidays are ignored."
        ),
    )
    slot_step_minutes = models.PositiveSmallIntegerField(
        _("Grid (minutes)"),
        default=15,
        help_text=_("Start times are offered in these steps, e.g. 15 = 8:00, 8:15, 8:30."),
    )
    buffer_minutes = models.PositiveSmallIntegerField(
        _("Break after an appointment (minutes)"),
        default=10,
        help_text=_("Kept free after every appointment, e.g. for tidying up or notes."),
    )
    horizon_days = models.PositiveSmallIntegerField(
        _("Bookable up to (days ahead)"), default=90, help_text=_("Patients cannot request appointments further ahead.")
    )
    max_open_requests = models.PositiveSmallIntegerField(
        _("Max. open requests per patient"),
        default=3,
        help_text=_("Unconfirmed requests one patient may have at the same time."),
    )
    reminder_days_before = models.PositiveSmallIntegerField(
        _("Appointment reminder (days before)"),
        default=1,
        help_text=_("By e-mail, phone or SMS (“Messages and reminders”); 0 = no reminders."),
    )
    appointment_retention_months = models.PositiveSmallIntegerField(
        _("Delete appointments after (months)"),
        null=True,
        blank=True,
        help_text=_(
            "Past appointments (including cancelled ones and blocked time) are deleted at night once they "
            "are older than this number of months. Empty = do not delete automatically. Set the period "
            "after a legal review and name it in the privacy notice."
        ),
    )

    class Meta:
        verbose_name = _("Appointment rules")
