"""Bank import confirm (T-039). OWNER: Track B.

POST only. Commit logic lives in bank_commit.py and runs inside services.confirm_batch's single
transaction. Owner rule (2026-12-01): a batch with rows that would be skipped is confirmed only
when the user ticks the acknowledgement ("acknowledge_skip") that those rows will be skipped.
The choice UI is in the preview (Track A, T-036); the rule is enforced here on the server."""

from django.contrib import messages
from django.db import IntegrityError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from apps.core.guards import consent_required

from . import preview
from .models import ImportBatch
from .services import BatchStateError, confirm_batch

ACK_FIELD = "acknowledge_skip"


@consent_required
@require_POST
def bank_confirm(request: HttpRequest, batch_id) -> HttpResponse:
    try:
        batch = ImportBatch.objects.for_user(request.user).get(pk=batch_id)
    except (ImportBatch.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404 from exc
    if batch.kind != ImportBatch.BANK:  # holdings batches confirm on their own screen (T-044)
        return redirect("imports:holdings_preview", batch_id=batch.pk)
    # One rule with the preview screen: acknowledgement iff rows would be skipped. Counted in ROWS.
    skipped = preview.skipped_rows(batch) if batch.status == ImportBatch.PREVIEWED else 0
    if skipped and not request.POST.get(ACK_FIELD):
        messages.warning(
            request,
            f"{skipped} row{'s' if skipped != 1 else ''} would be skipped. "
            "Tick the box to import the good rows and skip the rest, "
            "or fix the file and upload it again. Nothing was imported.",
        )
        return redirect("imports:preview", batch_id=batch.pk)
    try:
        done = confirm_batch(request.user, batch_id)
    except ImportBatch.DoesNotExist as exc:
        raise Http404 from exc
    except BatchStateError as exc:
        messages.warning(request, str(exc))
        return redirect("imports:index")
    except IntegrityError:
        # Race: another import inserted some of these rows after our duplicate check. The unique
        # index blocked the insert and confirm_batch's atomic block already rolled everything
        # back (batch still previewed, file kept), so the user can simply review again.
        messages.warning(
            request,
            "Another import just added some of these rows. Please review the preview again.",
        )
        return redirect("imports:preview", batch_id=batch.pk)
    counts = done.commit_counts or {}
    created = counts.get("created", done.row_count)
    dups = counts.get("duplicates", 0)
    text = f"Imported {created} row{'s' if created != 1 else ''}."
    if dups:
        text += f" Skipped {dups} already imported (duplicate) row{'s' if dups != 1 else ''}."
    if skipped:
        text += f" Skipped {skipped} row{'s' if skipped != 1 else ''}."
    messages.success(request, text + " The original file has been deleted.")
    return redirect("imports:index")
