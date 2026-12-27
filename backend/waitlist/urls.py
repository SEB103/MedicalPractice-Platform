from django.urls import path

from . import api

urlpatterns = [
    path("waitlist/", api.WaitlistView.as_view(), name="api-waitlist"),
    path("waitlist/<int:pk>/", api.WaitlistEntryView.as_view(), name="api-waitlist-entry"),
    path("waitlist/<int:pk>/wait/", api.WaitlistWaitView.as_view(), name="api-waitlist-wait"),
]
