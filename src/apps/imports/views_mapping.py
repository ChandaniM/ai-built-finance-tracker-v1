"""Column mapping view (T-035). OWNER: Track A.

GET shows the auto-guessed mapping for the staged file; POST validates the user's choice,
re-parses the file with it, stores the result on the pending batch and goes to the preview.
Nothing is written to the ledger. READY = True makes the upload view send users here.
"""

from django.contrib import messages
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from apps.core.guards import consent_required

from . import mapping as m
from .models import ImportBatch

READY = True  # T-035 works: upload redirects to the mapping screen (flag read by views.py)


def _pending(request: HttpRequest, batch_id) -> ImportBatch:
    try:
        return ImportBatch.objects.for_user(request.user).get(pk=batch_id)
    except (ImportBatch.DoesNotExist, ValueError) as exc:
        raise Http404 from exc


def _render(request, batch, table, chosen, problems=(), status=200):
    cols = m.columns(table, chosen)
    missing = [label for key, label in m.FIELDS if key not in chosen]
    ctx = {
        "active": "imports",
        "batch": batch,
        "cols": cols,
        "fields": m.FIELDS,
        "problems": list(problems),
        "missing": missing,
        "unknown": [c for c in cols if c.status == "unknown"],
    }
    return render(request, "imports/mapping.html", ctx, status=status)


@consent_required
@require_http_methods(["GET", "POST"])
def mapping(request: HttpRequest, batch_id) -> HttpResponse:
    batch = _pending(request, batch_id)
    if batch.status != ImportBatch.PREVIEWED:
        messages.warning(request, "This import was already finished.")
        return redirect("imports:index")
    if batch.kind != ImportBatch.BANK:  # no mapping screen for SIP / stocks (T-044)
        return redirect("imports:holdings_preview", batch_id=batch.pk)
    try:
        table = m.read_table(batch)
    except m.MappingProblem as exc:
        messages.warning(request, str(exc))
        return redirect("imports:index")

    if request.method == "GET":
        return _render(request, batch, table, m.proposed(batch, m.headers_of(table)))

    count = len(table[0])
    posted = {k: v for k, v in request.POST.items() if k.startswith("col_")}
    chosen, problems = m.validate_choice(posted, count)
    if problems:
        return _render(request, batch, table, chosen, problems, status=400)

    with transaction.atomic():
        locked = ImportBatch.objects.for_user(request.user).select_for_update().get(pk=batch.pk)
        if locked.status != ImportBatch.PREVIEWED:
            messages.warning(request, "This import was already finished.")
            return redirect("imports:index")
        m.save_to_batch(locked, m.parse_with(table, chosen))
    return redirect("imports:preview", batch_id=batch.pk)
