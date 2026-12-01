"""Preview view (T-036). OWNER: Track A.

Read-only (GET): shows parsed rows, rows that failed with reasons, and the confirm / cancel /
fix-and-reupload / enter-manually choices. Saves nothing and never touches the ledger.
The confirm form posts to `imports:bank_confirm` (Track B, T-039).
"""

from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

from apps.core.guards import consent_required

from . import preview as p
from .models import ImportBatch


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
    ctx = p.build(batch, request.GET.get("show", p.SHOW_ALL), request.GET.get("page", 1))
    return render(request, "imports/preview.html", ctx)
