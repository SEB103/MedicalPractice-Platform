from django.urls import path

from .api import TextsView

urlpatterns = [path("texts/", TextsView.as_view(), name="api-texts")]
