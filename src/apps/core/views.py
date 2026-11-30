from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render

from apps.profiles.models import Profile, get_profile

from .guards import consent_required


@consent_required
def home(request: HttpRequest) -> HttpResponse:
    """PLACEHOLDER home page (T-005); the real dashboard arrives later (T-050).

    Onboarding resume (FR-5): no profile -> step 1; step 1 saved but step 2 not yet left -> hub;
    step 2 skipped -> this page with a "Finish setup" banner.
    """
    profile = get_profile(request.user)
    if profile is None:
        return redirect("profiles:step1")
    if profile.onboarding_step == Profile.STEP1_SAVED:
        return redirect("profiles:step2")
    skipped = profile.onboarding_step == Profile.STEP2_SKIPPED
    context = {"active": "dashboard", "skipped_step2": skipped}
    return render(request, "home.html", context)


def health(request: HttpRequest) -> JsonResponse:
    """Liveness plus database check. Returns no user data."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error", "database": "down"}, status=503)
    return JsonResponse({"status": "ok", "database": "up"})
