from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render

from .guards import consent_required


@consent_required
def home(request: HttpRequest) -> HttpResponse:
    """PLACEHOLDER home page (T-005). Replaced by the real landing page in a later task."""
    return render(request, "home.html", {"active": "dashboard"})


def health(request: HttpRequest) -> JsonResponse:
    """Liveness plus database check. Returns no user data."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error", "database": "down"}, status=503)
    return JsonResponse({"status": "ok", "database": "up"})
