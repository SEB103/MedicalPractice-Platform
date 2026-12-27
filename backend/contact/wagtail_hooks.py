"""Admin menu “Messages”: read, mark as done, delete (Praxisleitung). Nobody can write or edit them."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse
from django.utils.functional import cached_property
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from wagtail import hooks
from wagtail.admin.ui.tables import Column, TitleColumn
from wagtail.admin.views.generic import InspectView
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.permission_policies.base import ModelPermissionPolicy

from practice.admin_ui import CountedMenuItem, LocalTimeInspectMixin, StatusBadgeColumn

from . import services
from .models import ContactMessage, ContactSettings


@hooks.register("register_log_actions")
def register_contact_log_actions(actions):
    for key, label in (
        ("contact.received", _("Message received")),
        ("contact.done", _("Message marked as done")),
        ("contact.reopened", _("Message marked as open")),
    ):
        actions.register_action(key, label, label)


class ReadOnlyPolicy(ModelPermissionPolicy):
    """Nobody adds or changes messages in the admin, not even a superuser."""

    def user_has_permission(self, user, action):
        return action in ("view", "delete") and super().user_has_permission(user, action)

    def user_has_any_permission(self, user, actions):
        return any(self.user_has_permission(user, action) for action in actions)


def message_url(message: ContactMessage) -> str:
    return reverse("messages:inspect", args=[message.pk])


class MessageView(LocalTimeInspectMixin, InspectView):
    template_name = "contact/admin/message.html"

    def get_page_subtitle(self):
        return self.object.name  # ``str()`` stays anonymous for audit logs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_handle"] = self.request.user.has_perm("contact.handle_contactmessage")
        return context


class MessageViewSet(ModelViewSet):
    model = ContactMessage
    name = "messages"
    icon = "comment"
    menu_label = _("Messages")
    menu_order = 111
    add_to_admin_menu = True
    form_fields = ["topic"]  # required by Wagtail; the policy above opens no form
    inspect_view_enabled = True
    inspect_view_class = MessageView
    inspect_view_fields = ["topic", "created_at", "handled_at", "handled_by"]
    copy_view_enabled = False
    search_fields = ["name", "email", "phone"]
    list_filter = ["topic"]
    list_display = [
        TitleColumn("name", label=_("Name"), get_url=message_url),
        Column("topic", label=_("Topic"), accessor="get_topic_display"),
        "created_at",
        StatusBadgeColumn("status", label=_("Status"), accessor="status_label"),
    ]

    @cached_property
    def permission_policy(self):
        return ReadOnlyPolicy(self.model)

    @cached_property
    def menu_item_class(self):
        viewset = self

        class MessagesMenuItem(CountedMenuItem):
            live_key = "messages"

            def is_shown(self, request):
                if not viewset.permission_policy.user_has_permission(request.user, "view"):
                    return False
                return ContactSettings.load().enabled or ContactMessage.objects.exists()

            def get_count(self, request) -> int:
                return services.open_messages()

        return MessagesMenuItem


@hooks.register("register_admin_viewset")
def register_message_viewset():
    return MessageViewSet()


ACTIONS = {
    "done": (services.mark_done, _("The message is marked as done.")),
    "reopen": (services.reopen, _("The message is open again.")),
}


@require_POST
def message_action(request, pk, action):
    if action not in ACTIONS or not request.user.has_perm("contact.handle_contactmessage"):
        raise PermissionDenied
    message = get_object_or_404(ContactMessage, pk=pk)
    func, text = ACTIONS[action]
    func(message, by=request.user)
    messages.success(request, text)
    return redirect("messages:index" if action == "done" else message_url(message))


@hooks.register("register_admin_urls")
def register_message_action_url():
    return [path("messages/<int:pk>/<str:action>/", message_action, name="contact_message_action")]
