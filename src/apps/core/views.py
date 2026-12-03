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
    from apps.dashboard.views import render_dashboard  # Sprint 5: "/" is now the dashboard

    return render_dashboard(request, profile)


# Sidebar sections that are not built yet. Plain statements only: no dates, no fake data.
SECTIONS = {
    "expenses": (
        "Expenses",
        "Here you will see and add your spending: cash expenses and the rows from your bank files.",
    ),
    "investments": (
        "Investments",
        "Here you will see your SIPs and stock holdings and what you have put in so far.",
    ),
    "imports": (
        "Imports",
        "Here you will upload bank, SIP and stock files, check them, and then save them.",
    ),
    "account": (
        "Account",
        "Here you will manage your account and your data, including deleting everything we hold.",
    ),
}


def make_section(key: str):
    title, what = SECTIONS[key]

    @consent_required
    def view(request: HttpRequest) -> HttpResponse:
        """PLACEHOLDER page (labelled): the feature is not built; says so plainly."""
        context = {"active": key, "title": title, "what": what}
        return render(request, "coming_soon.html", context)

    view.__name__ = f"section_{key}"
    return view


def server_error(request: HttpRequest) -> HttpResponse:
    """Styled 500 page.

    Django's default 500 view renders without a request, so there is no signed-in shell. This one
    tries the shell version (sidebar when signed in) and falls back to a standalone page if
    rendering the shell itself fails (for example the database is down).
    """
    from django.template.loader import render_to_string

    try:
        html = render_to_string("500.html", request=request)
    except Exception:
        html = render_to_string("500_plain.html")
    return HttpResponse(html, status=500)


def health(request: HttpRequest) -> JsonResponse:
    """Liveness plus database check. Returns no user data."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error", "database": "down"}, status=503)
    return JsonResponse({"status": "ok", "database": "up"})
