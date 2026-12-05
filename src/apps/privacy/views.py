"""Account and privacy page, slip deletion, delete-all (T-056, T-057, T-058)."""

import logging
from datetime import UTC, datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.guards import consent_required
from apps.core.scoped import get_for_user_or_404
from apps.documents.models import Document
from apps.profiles.models import get_profile

from . import audit, export, slips
from .deletion import DeletionError, delete_account
from .models import AuditEvent

log = logging.getLogger(__name__)
CONFIRM_WORD = "DELETE"
DELETED_SALT = "privacy.deleted-receipt"
DELETED_MAX_AGE = 15 * 60  # the verified-deletion screen can be reopened for 15 minutes


@consent_required
def account(request: HttpRequest) -> HttpResponse:
    context = {
        "active": "account",
        "profile": get_profile(request.user),
        "slips": slips.list_slips(request.user),
    }
    return render(request, "privacy/account.html", context)


@consent_required
@require_POST
def export_data(request: HttpRequest) -> HttpResponse:
    """Download my data as a ZIP of CSVs. POST (CSRF-protected) because it writes an audit row."""
    payload = export.build_zip(request.user)
    audit.record(AuditEvent.EXPORT, user=request.user, request=request)  # no amounts
    response = HttpResponse(payload, content_type="application/zip")
    response["Content-Disposition"] = 'attachment; filename="finance-tracker-export.zip"'
    response["Cache-Control"] = "private, no-store"
    return response


@consent_required
@require_POST
def delete_slip(request: HttpRequest, doc_id) -> HttpResponse:
    doc = get_for_user_or_404(Document, request.user, id=doc_id, kind=Document.SALARY_SLIP)
    slips.delete_slip(request.user, doc, request)
    messages.success(request, "Your salary slip has been deleted.")
    return redirect("privacy:account")


@login_required  # not consent_required: someone who declined consent may delete their account
@require_http_methods(["GET", "POST"])
def delete_all(request: HttpRequest) -> HttpResponse:
    """Confirm screen (type DELETE). On success: everything and the account are gone, the
    session ends, and the user lands on the verified-deletion receipt."""
    error = ""
    if request.method == "POST":
        if request.POST.get("confirm", "") != CONFIRM_WORD:
            error = "Type DELETE exactly, in capitals."
        else:
            try:
                report = delete_account(request.user, request)
            except DeletionError:
                log.error("delete-all verification failed for user#%s", request.user.pk)
                return render(request, "privacy/delete_failed.html", status=500)
            logout(request)  # the session row is already gone; this clears the cookie state
            receipt = signing.dumps(
                {
                    "rows": report.rows_remaining,
                    "files": report.files_remaining,
                    "at": int(report.verified_at),
                },
                salt=DELETED_SALT,
            )
            return redirect(f"{reverse('privacy:deleted')}?r={receipt}")
    context = {"error": error, "confirm_word": CONFIRM_WORD, "profile": get_profile(request.user)}
    return render(request, "privacy/delete_all.html", context, status=400 if error else 200)


def deleted(request: HttpRequest) -> HttpResponse:
    """Verified-deletion screen. Public (the user no longer exists) but only shows a
    server-signed receipt; anything else goes to sign-in."""
    try:
        data = signing.loads(request.GET.get("r", ""), salt=DELETED_SALT, max_age=DELETED_MAX_AGE)
        when = datetime.fromtimestamp(int(data["at"]), tz=UTC)
        rows, files = int(data["rows"]), int(data["files"])
    except (signing.BadSignature, KeyError, TypeError, ValueError):
        return redirect("accounts:login")
    context = {"rows": rows, "files": files, "when": timezone.localtime(when)}
    response = render(request, "privacy/deleted.html", context)
    response["Cache-Control"] = "private, no-store"
    return response
