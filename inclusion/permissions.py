from django.conf import settings
from django.utils.crypto import constant_time_compare
from rest_framework.permissions import BasePermission


class HasPredictKey(BasePermission):
    """Requires the X-API-Key header when PREDICT_API_KEY is configured."""

    message = "A valid X-API-Key header is required."

    def has_permission(self, request, view):
        expected = settings.PREDICT_API_KEY
        return not expected or constant_time_compare(request.headers.get("X-API-Key", ""), expected)
