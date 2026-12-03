"""Import staging, all-or-nothing confirm, cancel (T-034, FR-22, arch s.5 steps 6-7).

Staging keeps the original file under MEDIA_ROOT/imports/<random key> (private, no web path)
so the column-mapping screen (S4) can re-read it. Confirm and cancel both delete it.
Confirm flips the batch and, via bank_commit (T-039, Sprint 4), writes the good rows to the
ledger in the same transaction (supersedes the Sprint 3 "batch record only" rule).
Nothing here logs file names, contents or amounts; log lines carry batch ids only.
"""

from __future__ import annotations

import hashlib
import logging
import secrets
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from . import bank_commit
from .models import ImportBatch
from .parser import ParseResult
from .safety import CheckedUpload

logger = logging.getLogger(__name__)
IMPORTS_DIR = "imports"


class BatchStateError(Exception):
    """The batch is not in a state that allows this action (already confirmed, cancelled...)."""


def file_path(storage_key: str) -> Path:
    return Path(settings.MEDIA_ROOT) / IMPORTS_DIR / storage_key


def _remove_file(batch_id, storage_key: str) -> None:
    if not storage_key:
        return
    try:
        file_path(storage_key).unlink(missing_ok=True)
    except OSError:
        logger.warning("import file could not be deleted for batch %s", batch_id)


def stage_batch(
    user, checked: CheckedUpload, result: ParseResult, kind: str = ImportBatch.BANK
) -> ImportBatch:
    """Store the original and create a `previewed` batch. An older pending batch is cancelled,
    so each user holds at most one staged file at a time (bounds storage)."""
    for old in ImportBatch.objects.for_user(user).filter(status=ImportBatch.PREVIEWED):
        cancel_batch(user, old.pk)
    key = secrets.token_hex(24) + "." + checked.fmt
    path = file_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as out:
            out.write(checked.data)
        return ImportBatch.objects.create(
            user=user,
            kind=kind,
            source_format=checked.fmt,
            file_sha256=hashlib.sha256(checked.data).hexdigest(),
            storage_key=key,
            column_mapping=result.column_mapping,
            rows=result.rows,
            row_errors=result.row_errors,
            row_count=len(result.rows),
            error_count=result.error_count,
        )
    except Exception:
        path.unlink(missing_ok=True)
        raise


def confirm_batch(user, batch_id) -> ImportBatch:
    """All-or-nothing: the batch becomes `committed` in one transaction, or nothing changes.
    The original file is deleted after that transaction succeeds."""
    with transaction.atomic():
        batch = _locked(user, batch_id)
        if batch.status != ImportBatch.PREVIEWED:
            raise BatchStateError("This import was already finished.")
        if batch.row_count == 0:
            raise BatchStateError("There are no valid rows to import.")
        key = batch.storage_key
        # Track B hook (T-116 seam); raising rolls back everything. Holdings batches give back
        # created/replaced/skipped counts, kept on the instance (not saved) for the confirm view.
        counts = bank_commit.on_commit(batch)
        batch.status = ImportBatch.COMMITTED
        batch.committed_at = timezone.now()
        batch.storage_key = ""
        batch.save(update_fields=["status", "committed_at", "storage_key"])
    _remove_file(batch.pk, key)
    batch.commit_counts = counts
    return batch


def cancel_batch(user, batch_id) -> ImportBatch:
    """Cancel a pending import: staged rows are dropped and the original file is deleted."""
    with transaction.atomic():
        batch = _locked(user, batch_id)
        if batch.status != ImportBatch.PREVIEWED:
            raise BatchStateError("This import was already finished.")
        key = batch.storage_key
        batch.status = ImportBatch.CANCELLED
        batch.storage_key = ""
        batch.rows = []
        batch.row_errors = []
        batch.row_count = 0  # staged rows are gone, so the counts must not claim otherwise
        batch.error_count = 0
        batch.save(
            update_fields=[
                "status",
                "storage_key",
                "rows",
                "row_errors",
                "row_count",
                "error_count",
            ]
        )
    _remove_file(batch.pk, key)
    return batch


def _locked(user, batch_id) -> ImportBatch:
    try:
        return ImportBatch.objects.for_user(user).select_for_update().get(pk=batch_id)
    except (ImportBatch.DoesNotExist, ValueError, TypeError) as exc:
        raise ImportBatch.DoesNotExist from exc
