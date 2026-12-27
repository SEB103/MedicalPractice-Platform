"""The patient's own waiting list entries under /api/v1/waitlist/."""

from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from appointments.api import ApprovedPatientMixin, ServiceSerializer
from config.api_errors import TextAPIException
from practice.models import Service
from texts.catalog import t

from . import services
from .models import WaitlistEntry


class TooManyWaitlistEntries(TextAPIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "too_many_waitlist_entries"


class WaitlistEntrySerializer(serializers.ModelSerializer):
    service = ServiceSerializer(read_only=True)

    class Meta:
        model = WaitlistEntry
        fields = ["id", "service", "date_from", "date_to", "created_at", "notified_at"]


class WaitlistJoinSerializer(serializers.Serializer):
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.filter(is_active=True))
    date_from = serializers.DateField()
    date_to = serializers.DateField(help_text="After today, at most 365 days ahead")

    def validate(self, data):
        today = timezone.localdate()
        latest = today + timedelta(days=services.MAX_DAYS_AHEAD)
        if not today < data["date_to"] <= latest or data["date_from"] > data["date_to"]:
            raise serializers.ValidationError({"date_to": t("errors.api.waitlist_period")})
        return data


class WaitlistView(ApprovedPatientMixin, APIView):
    @extend_schema(responses=WaitlistEntrySerializer(many=True))
    def get(self, request):
        entries = services.current_entries(self.patient(request))
        return Response(WaitlistEntrySerializer(entries, many=True).data)

    @extend_schema(request=WaitlistJoinSerializer, responses={201: WaitlistEntrySerializer})
    def post(self, request):
        patient = self.patient(request)
        serializer = WaitlistJoinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            entry = services.join(patient, **serializer.validated_data)
        except services.TooManyEntries as error:
            raise TooManyWaitlistEntries from error
        return Response(WaitlistEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class WaitlistEntryView(ApprovedPatientMixin, APIView):
    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        get_object_or_404(WaitlistEntry, pk=pk, patient=self.patient(request)).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class WaitlistWaitView(ApprovedPatientMixin, APIView):
    """The free time did not suit: wait for another one."""

    @extend_schema(request=None, responses=WaitlistEntrySerializer)
    def post(self, request, pk):
        entry = get_object_or_404(WaitlistEntry, pk=pk, patient=self.patient(request))
        return Response(WaitlistEntrySerializer(services.wait_further(entry)).data)
