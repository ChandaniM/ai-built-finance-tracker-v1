"""Preview view (T-036). OWNER: Track A.

Read-only (GET): shows parsed rows, rows that failed with reasons, and the confirm / cancel /
fix-and-reupload / enter-manually choices. Saves nothing and never touches the ledger.
The confirm form posts to `imports:bank_confirm` (Track B, T-039).
"""

from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from apps.core.guards import consent_required

from . import preview as p
from .models import ImportBatch
from .views_bank import bank_confirm


@consent_required
@require_GET
def preview(request: HttpRequest, batch_id) -> HttpResponse:
    try:
        batch = ImportBatch.objects.for_user(request.user).get(pk=batch_id)
    except (ImportBatch.DoesNotExist, ValueError) as exc:
        raise Http404 from exc
    if batch.status != ImportBatch.PREVIEWED:
        messages.warning(request, "This import was already finished.")
        return redirect("imports:index")
    if batch.kind != ImportBatch.BANK:  # SIP / stocks have their own review screen (T-044)
        return redirect("imports:holdings_preview", batch_id=batch.pk)
    ctx = p.build(batch, request.GET.get("show", p.SHOW_ALL), request.GET.get("page", 1))
    return render(request, "imports/preview.html", ctx)


@consent_required
@require_POST
def save_tags(request: HttpRequest, batch_id) -> HttpResponse:
    """Save the per-row tags (works without JS: a plain form post, then back to the preview).
    Changes only the staged rows; the ledger is untouched until confirm."""
    try:
        batch = ImportBatch.objects.for_user(request.user).get(pk=batch_id)
    except (ImportBatch.DoesNotExist, ValueError) as exc:
        raise Http404 from exc
    if batch.status != ImportBatch.PREVIEWED:
        messages.warning(request, "This import was already finished.")
        return redirect("imports:index")
    back = reverse("imports:preview", args=[batch.pk])
    page = request.POST.get("page", "")
    if page.isdigit():
        back += f"?page={page}"
    try:
        p.apply_tags(batch, request.POST)
    except p.BadTagChoice:
        messages.error(request, "That tag is not one of the choices. Nothing was changed.")
        return redirect(back)
    if request.POST.get("import_now"):
        # B-1: Import pressed on the same form as the tag selects. The tags are saved above,
        # then Track B's bank_confirm (called, not edited) runs with the same POST (ack box too).
        return bank_confirm(request, batch.pk)
    messages.success(request, "Tags saved. The totals below are updated.")
    return redirect(back)
