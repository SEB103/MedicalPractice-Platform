"""Start fields with the free times of a day (``static/appointments/slot-picker.js``)."""

import json

from django import forms
from django.urls import reverse
from django.utils.translation import gettext as _
from wagtail.admin.widgets import AdminDateTimeInput


class SlotPickerMixin:
    """Give the service as attribute ``data-slot-service`` (id) or ``data-slot-service-input`` (element id).

    Optional: ``data-slot-exclude`` (id of the appointment to move) and ``data-slot-day`` (first day shown).
    """

    @property
    def media(self):
        return super().media + forms.Media(
            js=["appointments/slot-picker.js"], css={"all": ["appointments/slot-picker.css"]}
        )

    def get_context(self, name, value, attrs):
        texts = {
            "day": _("Day"),
            "times": _("Free times"),
            "choose": _("Choose a free time or enter another one below:"),
            "none": _("No free times on this day. Choose another day or enter a time below."),
            "service": _("Choose an appointment type to see free times."),
            "failed": _("The free times could not be loaded. Please enter the time below."),
        }
        attrs = {**(attrs or {}), "data-slot-url": reverse("appointments_slots"), "data-slot-texts": json.dumps(texts)}
        return super().get_context(name, value, attrs)


class SlotPickerInput(SlotPickerMixin, forms.DateTimeInput):
    """With the date and time chooser of the browser, for forms outside Wagtail's field layout."""

    input_type = "datetime-local"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%dT%H:%M")


class AdminSlotPickerInput(SlotPickerMixin, AdminDateTimeInput):
    pass
