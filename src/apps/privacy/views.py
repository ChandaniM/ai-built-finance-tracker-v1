"""Account and privacy page, slip deletion, delete-all (T-056, T-057, T-058)."""

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.core.guards import consent_required
from apps.core.scoped import get_for_user_or_404
from apps.documents.models import Document
from apps.profiles.models import get_profile

from . import slips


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
def delete_slip(request: HttpRequest, doc_id) -> HttpResponse:
    doc = get_for_user_or_404(Document, request.user, id=doc_id, kind=Document.SALARY_SLIP)
    slips.delete_slip(request.user, doc, request)
    messages.success(request, "Your salary slip has been deleted.")
    return redirect("privacy:account")
