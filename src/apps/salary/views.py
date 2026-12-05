"""Salary review (T-119): the /salary/ list and the accept / reject POSTs. Ids only in the audit
log, no amounts anywhere in logs. Another user's match id gives 404."""

from __future__ import annotations

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.guards import consent_required
from apps.core.scoped import get_for_user_or_404
from apps.dashboard.services import month_key, parse_month
from apps.privacy import audit
from apps.privacy.models import AuditEvent
from apps.profiles.models import get_profile

from . import services
from .models import SalaryMatch


@consent_required
def index(request: HttpRequest) -> HttpResponse:
    profile = get_profile(request.user)
    matches = list(SalaryMatch.objects.for_user(request.user).select_related("transaction"))
    context = {
        "active": "dashboard",
        "employer": profile.employer_name if profile else "",
        "take_home": profile.monthly_take_home if profile else None,
        "matches": matches,
    }
    return render(request, "salary/index.html", context)


def _decide(request: HttpRequest, match_id, accept: bool) -> HttpResponse:
    match = get_for_user_or_404(SalaryMatch, request.user, id=match_id)
    if services.decide(match, accept):
        audit.record(
            AuditEvent.SALARY_ACCEPT if accept else AuditEvent.SALARY_REJECT,
            user=request.user,
            obj=match,
            request=request,
        )
        messages.success(
            request,
            "Salary credit accepted." if accept else "Salary credit rejected.",
        )
    else:
        messages.info(request, "This credit already matches your salary exactly.")
    if request.POST.get("back") == "dashboard":
        year, month = parse_month(request.POST.get("month"), timezone.localdate())
        return redirect(f"{reverse('dashboard:index')}?month={month_key(year, month)}")
    return redirect("salary:index")


@consent_required
@require_POST
def accept(request: HttpRequest, match_id) -> HttpResponse:
    return _decide(request, match_id, True)


@consent_required
@require_POST
def reject(request: HttpRequest, match_id) -> HttpResponse:
    return _decide(request, match_id, False)
