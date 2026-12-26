from django.db import DatabaseError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import status


class ReadyView(APIView):
    """For an external monitor: 200 if database and scheduler work, otherwise 503. No details."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses={200: OpenApiTypes.OBJECT, 503: OpenApiTypes.OBJECT})
    def get(self, request):
        try:
            ready = status.scheduler_alive()
        except DatabaseError:
            ready = False
        if ready:
            return Response({"status": "ok"})
        return Response({"status": "unavailable"}, status=503)
