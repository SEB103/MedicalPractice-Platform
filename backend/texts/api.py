"""Public interface texts for the website (no personal data)."""

from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalog import languages, texts_for


class TextsSerializer(serializers.Serializer):
    language = serializers.ChoiceField(choices=settings.LANGUAGES)
    version = serializers.CharField(help_text="Changes whenever a text changes (also the ETag).")
    texts = serializers.DictField(child=serializers.CharField(), help_text="Text key -> text.")


class TextsView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[OpenApiParameter("lang", str, enum=["en", "de"], description="Language; default German.")],
        responses={200: TextsSerializer, 304: None, 400: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        language = request.query_params.get("lang", settings.DEFAULT_SITE_LANGUAGE)
        if language not in languages():
            return Response(
                {"code": "unsupported_language", "message": "Unsupported language."}, status=400
            )
        version, texts = texts_for(language)
        etag = f'"{language}-{version}"'
        if request.headers.get("If-None-Match") == etag:
            response = Response(status=304)
        else:
            response = Response({"language": language, "version": version, "texts": texts})
        response["ETag"] = etag
        response["Cache-Control"] = "public, max-age=300"
        return response
