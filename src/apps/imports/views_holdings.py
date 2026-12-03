"""SIP and stock import screens (T-044, FR-8, FR-9).

Upload happens on the shared upload page (the user picks bank / SIP / stocks). The columns are
matched by header name (no mapping screen for holdings: the file must follow the template, see
decisions.md). This module is the review screen and the confirm POST:

- as_of_date: taken from a date column when every row has one; otherwise the user is asked on
  this screen (default today, never in the future).
- Rows with problems are skipped only when the user ticks the same acknowledgement the bank
  flow uses (`acknowledge_skip`).
- Confirm is all-or-nothing and deletes the original file (services.confirm_batch).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from apps.core.guards import consent_required

from . import parser_sip, parser_stock
from .models import ImportBatch
from .services import BatchStateError, confirm_batch
from .views_bank import ACK_FIELD

KIND_LABEL = {ImportBatch.SIP: "SIP statement", ImportBatch.STOCK: "Stock holdings"}


def _holdings_batch(request: HttpRequest, batch_id) -> ImportBatch:
    try:
        batch = ImportBatch.objects.for_user(request.user).get(pk=batch_id)
    except (ImportBatch.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404 from exc
    if batch.kind not in KIND_LABEL:
        raise Http404
    return batch


def _skipped(batch: ImportBatch) -> int:
    return len({e["row"] for e in batch.row_errors if e.get("row") is not None})


@consent_required
@require_GET
def holdings_template(request: HttpRequest, kind: str) -> HttpResponse:
    """Header-only CSV templates (T-042, T-043)."""
    module = {"sip": parser_sip, "stock": parser_stock}.get(kind)
    if module is None:
        raise Http404
    response = HttpResponse(module.template_csv(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{module.FILENAME}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


@consent_required
@require_GET
def holdings_preview(request: HttpRequest, batch_id) -> HttpResponse:
    batch = _holdings_batch(request, batch_id)
    if batch.status != ImportBatch.PREVIEWED:
        messages.warning(request, "This import was already finished.")
        return redirect("imports:index")
    rows = batch.rows
    dated = [r for r in rows if r.get("as_of")]
    ctx = {
        "active": "imports",
        "batch": batch,
        "kind_label": KIND_LABEL[batch.kind],
        "rows": [{**r, "pl": Decimal(r["current"]) - Decimal(r["invested"])} for r in rows[:200]],
        "more": max(0, len(rows) - 200),
        "skipped": _skipped(batch),
        "total_invested": sum((Decimal(r["invested"]) for r in rows), Decimal("0")),
        "total_current": sum((Decimal(r["current"]) for r in rows), Decimal("0")),
        "needs_date": len(dated) < len(rows),
        "today": timezone.localdate().isoformat(),
    }
    return render(request, "imports/holdings_preview.html", ctx)


@consent_required
@require_POST
def holdings_confirm(request: HttpRequest, batch_id) -> HttpResponse:
    batch = _holdings_batch(request, batch_id)
    back = redirect("imports:holdings_preview", batch_id=batch.pk)
    if batch.status != ImportBatch.PREVIEWED:
        messages.warning(request, "This import was already finished.")
        return redirect("imports:index")
    skipped = _skipped(batch)
    if skipped and not request.POST.get(ACK_FIELD):
        messages.warning(
            request,
            f"{skipped} row{'s' if skipped != 1 else ''} would be skipped. Tick the box to "
            "import the good rows and skip the rest, or fix the file and upload it again. "
            "Nothing was imported.",
        )
        return back
    if any(not r.get("as_of") for r in batch.rows):
        try:
            chosen = date.fromisoformat(request.POST.get("as_of_date", ""))
        except ValueError:
            chosen = None
        if chosen is None or chosen > timezone.localdate():
            messages.error(request, "Choose the date these holdings are as of (not in the future).")
            return back
        batch.rows = [{**r, "as_of": r.get("as_of") or chosen.isoformat()} for r in batch.rows]
        batch.save(update_fields=["rows"])
    try:
        done = confirm_batch(request.user, batch.pk)
    except ImportBatch.DoesNotExist as exc:
        raise Http404 from exc
    except BatchStateError as exc:
        messages.warning(request, str(exc))
        return redirect("imports:index")
    text, level = commit_summary(done.commit_counts or {}, skipped)
    level(request, text + " The original file has been deleted.")
    return redirect("dashboard:investments")


def commit_summary(counts: dict[str, int], bad_rows: int):
    """Honest one-line summary from upsert_holding outcomes. Returns (text, messages level fn)."""
    added, updated = counts.get("created", 0), counts.get("replaced", 0)
    older = counts.get("skipped", 0)
    if older and not (added or updated):
        text = (
            f"Nothing was imported: all {older} holding{'s' if older != 1 else ''} in this file "
            "are older than the data you already have, so your data is unchanged."
        )
        level = messages.warning
    else:
        parts = []
        if updated:
            parts.append(f"{updated} updated")
        if added:
            parts.append(f"{added} added")
        if older:
            parts.append(f"{older} skipped because newer data already exists")
        text = ", ".join(parts).capitalize() + "."
        level = messages.success
    if bad_rows:
        text += f" {bad_rows} row{'s' if bad_rows != 1 else ''} with problems skipped."
    return text, level
