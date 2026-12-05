from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from apps.core.guards import consent_required

from .models import NOTICE_VERSION, Profile, current_consent, get_profile, record_consent
from .services import edit_profile, submit_step1

CONSENT_ERROR = "Tick the box to agree before you continue. Without it we cannot store anything."
CTC_NOTE = (
    "Saved. Your annual CTC looks low for this monthly salary; "
    "you can check both numbers again later."
)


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


@consent_required
@require_http_methods(["GET", "POST"])
def step1(request: HttpRequest) -> HttpResponse:
    """Onboarding step 1 (FR-1..4, FR-23)."""
    if get_profile(request.user) is not None:
        return redirect("profiles:step2")
    if request.method == "GET":
        return render(
            request,
            "profiles/step1.html",
            {"flat": True, "form": {}, "errors": {}, "max_upload_bytes": settings.MAX_UPLOAD_BYTES},
        )

    result = submit_step1(request.user, request.POST, request.FILES)
    if result.under_18:
        # Nothing is echoed back or kept: no form values, no draft, no session data.
        return render(request, "profiles/under18.html", {"flat": True})
    if result.already_saved:
        return redirect("profiles:step2")
    if result.saved is not None:
        if result.ctc_warning:
            messages.warning(request, CTC_NOTE)
        return redirect("profiles:step2")
    context = {
        "flat": True,
        "max_upload_bytes": settings.MAX_UPLOAD_BYTES,
        "file_was_chosen": "slip" in request.FILES,  # browsers drop it on any failed submit
        # Text fields stay filled after an error (S2-5). A file input cannot be re-filled by
        # the server, so the file is never echoed; see decisions.md.
        "form": {
            k: request.POST.get(k, "") for k in ("name", "age", "salary", "ctc", "employer_name")
        },
        "errors": result.errors,
        "error_items": list(result.errors.items()),
        "ctc_warning": result.ctc_warning,
        "twelve_salary": result.salary * 12 if result.salary is not None else None,
        "ctc": result.ctc,
    }
    return render(request, "profiles/step1.html", context, status=400)


@consent_required
@require_http_methods(["GET", "POST"])
def edit(request: HttpRequest) -> HttpResponse:
    """Edit name, age, salary, CTC and optionally replace the slip (T-118)."""
    profile = get_profile(request.user)
    if profile is None:
        return redirect("profiles:step1")
    base = {"max_upload_bytes": settings.MAX_UPLOAD_BYTES}
    if request.method == "GET":
        form = {
            "name": profile.name,
            "age": str(profile.age),
            "salary": f"{profile.monthly_take_home:.2f}".removesuffix(".00"),
            "ctc": f"{profile.annual_ctc:.2f}".removesuffix(".00"),
            "employer_name": profile.employer_name,
        }
        return render(request, "profiles/edit.html", {**base, "form": form, "errors": {}})

    result = edit_profile(request.user, profile, request.POST, request.FILES, request)
    if result.under_18:
        # Refused, nothing saved, nothing echoed.
        return render(request, "profiles/edit_under18.html", {}, status=400)
    if result.saved:
        messages.success(request, "Your details are saved.")
        if result.ctc_warning:
            messages.warning(request, CTC_NOTE)
        return redirect("privacy:account")
    context = {
        **base,
        "file_was_chosen": "slip" in request.FILES,
        "form": {
            k: request.POST.get(k, "") for k in ("name", "age", "salary", "ctc", "employer_name")
        },
        "errors": result.errors,
        "error_items": list(result.errors.items()),
        "ctc_warning": result.ctc_warning,
        "twelve_salary": result.salary * 12 if result.salary is not None else None,
        "ctc": result.ctc,
    }
    return render(request, "profiles/edit.html", context, status=400)


@consent_required
@require_http_methods(["GET", "POST"])
def step2(request: HttpRequest) -> HttpResponse:
    """Step 2 hub (FR-5): skip or finish. Progress lives in Profile.onboarding_step."""
    profile = get_profile(request.user)
    if profile is None:
        return redirect("profiles:step1")
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "skip":
            if profile.onboarding_step < Profile.STEP2_SKIPPED:
                profile.onboarding_step = Profile.STEP2_SKIPPED
                profile.save(update_fields=["onboarding_step"])
            return redirect("/")
        if action == "finish":
            profile.onboarding_step = Profile.STEP2_DONE
            profile.save(update_fields=["onboarding_step"])
            return redirect("/")
    return render(request, "profiles/step2.html", {"flat": True, "profile": profile})
