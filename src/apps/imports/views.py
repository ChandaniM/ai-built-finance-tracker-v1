"""Import views (Track B). T-033 minimal upload page, T-034 confirm and cancel.

Minimal on purpose (Owner, 2026-12-01): one upload form and the row/column error list. No column
mapping and no row preview yet; those arrive in Sprint 4 (T-035, T-036).
"""

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.core.guards import consent_required

from . import views_bank, views_mapping, views_pdf
from .models import ImportBatch
from .parser import MAX_ERRORS_KEPT, parse_statement
from .parser_sip import parse_sip
from .parser_stock import parse_stock
from .safety import UploadRejected, check_upload
from .services import BatchStateError, cancel_batch, stage_batch


def _context(request: HttpRequest, **extra) -> dict:
    user = request.user
    pending = ImportBatch.objects.for_user(user).filter(status=ImportBatch.PREVIEWED).first()
    recent = ImportBatch.objects.for_user(user).filter(status=ImportBatch.COMMITTED)[:5]
    return {
        "active": "imports",
        "batch": pending,
        "recent": recent,
        "max_mb": settings.IMPORTS["MAX_FILE_BYTES"] // (1024 * 1024),
        "max_rows": f"{settings.IMPORTS['MAX_ROWS']:,}",  # "20,000", same as the error text
        "errors_cap": MAX_ERRORS_KEPT,
        **extra,
    }


@consent_required
def index(request: HttpRequest) -> HttpResponse:
    if request.method != "POST":
        return render(request, "imports/index.html", _context(request))

    upload = request.FILES.get("statement")
    if upload is None:
        reason = "Choose a CSV or XLSX statement first."
        return render(request, "imports/index.html", _context(request, reject=reason), status=400)
    kind = request.POST.get("kind", ImportBatch.BANK)
    parse = {
        ImportBatch.BANK: parse_statement,
        ImportBatch.SIP: parse_sip,
        ImportBatch.STOCK: parse_stock,
    }.get(kind)
    if parse is None:
        reason = "Choose what you are uploading: bank statement, SIP statement or stocks."
        return render(request, "imports/index.html", _context(request, reject=reason), status=400)
    try:
        checked = check_upload(upload)
        result = parse(checked)
    except UploadRejected as exc:  # nothing has been stored at this point
        if views_pdf.READY and (upload.name or "").lower().endswith(".pdf"):
            return redirect("imports:pdf")  # Track B hook (T-038)
        return render(request, "imports/index.html", _context(request, reject=str(exc)), status=400)
    if kind != ImportBatch.BANK:  # SIP / stocks (T-044): header names only, no mapping screen
        if not result.rows:
            return render(
                request,
                "imports/index.html",
                _context(request, empty_result=result, kind=kind),
            )
        batch = stage_batch(request.user, checked, result, kind=kind)
        return redirect("imports:holdings_preview", batch_id=batch.pk)
    headers_unknown = any(e.reason.startswith("Required column not found") for e in result.errors)
    if not result.rows and not (headers_unknown and views_mapping.READY):
        # Parsed, but nothing usable: show the error list, keep nothing.
        return render(request, "imports/index.html", _context(request, empty_result=result))
    # Unrecognised headers: stage a zero-row batch so the user can map the columns (CEO, S4).
    batch = stage_batch(request.user, checked, result)
    if views_mapping.READY:  # Track A hook (T-035): upload goes to the mapping screen
        return redirect("imports:mapping", batch_id=batch.pk)
    return redirect("imports:index")


def _batch_action(request: HttpRequest, batch_id, action, done: str) -> HttpResponse:
    try:
        action(request.user, batch_id)
    except ImportBatch.DoesNotExist as exc:
        raise Http404 from exc
    except BatchStateError as exc:
        messages.warning(request, str(exc))
    else:
        messages.success(request, done)
    return redirect("imports:index")


@consent_required
@require_POST
def confirm(request: HttpRequest, batch_id) -> HttpResponse:
    """Old Sprint 3 route. It must not bypass the acknowledgement rule (CEO, S4), so it runs the
    same view as `imports:bank_confirm`."""
    return views_bank.bank_confirm(request, batch_id)


@consent_required
@require_POST
def cancel(request: HttpRequest, batch_id) -> HttpResponse:
    return _batch_action(
        request, batch_id, cancel_batch, "Import cancelled. The file has been deleted."
    )
