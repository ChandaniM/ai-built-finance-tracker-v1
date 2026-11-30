from django.conf import settings
from django.http import HttpRequest


def session_settings(request: HttpRequest) -> dict[str, int]:
    return {"session_warn_seconds": settings.SESSION_WARNING_SECONDS}
