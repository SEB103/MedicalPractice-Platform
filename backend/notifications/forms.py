"""Admin form of ``MessageSettings``: checks the mailbox and never shows the stored password."""

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import DomainNameValidator
from django.utils.translation import gettext_lazy as _
from wagtail.admin.forms import WagtailAdminModelForm

SERVER_FIELDS = ("provider", "host")


class MessageSettingsForm(WagtailAdminModelForm):
    new_password = forms.CharField(
        label=_("Password of the mailbox"),
        required=False,
        strip=True,
        max_length=200,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=_(
            "Google: an app password, not your normal password. It is stored encrypted and never shown again; "
            "leave the field empty to keep the stored one."
        ),
    )

    def clean(self):
        data = super().clean()
        provider = data.get("provider")
        if not provider or provider == "server":
            return data
        if not data.get("from_address"):
            self._require("from_address")
        if provider == "other":
            self._check_host(data.get("host", ""))
        if not data.get("new_password"):
            # A new server must not get the stored password: someone else could have entered it.
            if not self.instance.password_encrypted or any(name in self.changed_data for name in SERVER_FIELDS):
                self.add_error("new_password", _("Please enter the password of the mailbox."))
        return data

    def _require(self, field):
        if field not in self.errors:
            self.add_error(field, _("This field is required."))

    def _check_host(self, host):
        if not host:
            return self._require("host")
        try:
            DomainNameValidator(accept_idna=False)(host)
        except ValidationError:
            self.add_error("host", _("Enter the full name of a mail server, e.g. smtp.example.com."))

    def save(self, commit=True):
        if self.cleaned_data["provider"] == "server":
            self.instance.password_encrypted = ""
        elif self.cleaned_data.get("new_password"):
            self.instance.set_password(self.cleaned_data["new_password"])
        return super().save(commit)
