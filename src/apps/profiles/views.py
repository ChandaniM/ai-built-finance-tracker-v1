from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from .models import NOTICE_VERSION, current_consent, record_consent

CONSENT_ERROR = "Tick the box to agree before you continue. Without it we cannot store anything."


@login_required
def consent(request: HttpRequest) -> HttpResponse:
    existing = current_consent(request.user)
    error = None
    if request.method == "POST" and existing is None:
        if request.POST.get("consent") == "on":
            record_consent(request.user)
            return redirect("/")
        error = CONSENT_ERROR
    context = {
        "existing": existing,
        "error": error,
        "notice_version": NOTICE_VERSION,
        "flat": True,
        "backup_days": settings.BACKUP_RETENTION_DAYS,
    }
    return render(request, "profiles/consent.html", context, status=400 if error else 200)


@login_required
def declined(request: HttpRequest) -> HttpResponse:
    return render(request, "profiles/declined.html", {"flat": True})
