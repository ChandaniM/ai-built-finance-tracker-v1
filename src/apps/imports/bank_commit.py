"""Bank import commit (T-039, FR-7, FR-12, FR-22). OWNER: Track B.

`on_commit` is called by services.confirm_batch INSIDE its transaction.atomic block, after the
batch is locked and checked, before the status flips. It writes every good staged row to the
ledger. Any exception propagates, so the batch, the ledger rows and the file all stay as they
were (all-or-nothing). Rows with errors were never staged as good rows, so they are skipped.

Rules: credits are income (refunds and bank interest too); debits are spending; rows tagged
`transfer` or `investment` (see tags.py) get that ledger type and so are not spending.
Spending rows get the user's default category "Other". Account numbers in the note are masked
by masking.py (the one masking rule): only the last 4 digits are kept.
Dedupe (T-101, FR-11): rows whose dedupe_hash is already in the user's ledger are skipped, and
the count is returned for the success message. The DB also enforces it (partial unique index).
Nothing here logs amounts, notes or file contents.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from datetime import date
from decimal import Decimal

from apps.ledger.models import Category, Transaction
from apps.ledger.services import ensure_default_categories

from . import tags
from .masking import mask_account_numbers  # the ONE masking rule (T-041)
from .models import ImportBatch

CHUNK = 500  # rows per INSERT; failing in any chunk rolls back the earlier ones
MAX_NOTE = 200  # Transaction.note length
DEFAULT_DEBIT_CATEGORY = "Other"  # Owner/CEO decision 2026-12-01: imported spending gets "Other"


def _hash(user_id, when: date, direction: str, amount: Decimal, note: str, nth: int) -> str:
    """Stable per-row fingerprint for later duplicate detection (T-101). `nth` separates two
    genuinely identical rows inside one file."""
    raw = (
        f"{user_id}|{when.isoformat()}|{direction}|{amount}|{' '.join(note.lower().split())}|{nth}"
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def _other_category(user) -> Category:
    """The user's "Other" category, creating the default list first if they have none."""
    ensure_default_categories(user)
    return Category.objects.for_user(user).get(name=DEFAULT_DEBIT_CATEGORY)


def build_rows(batch: ImportBatch) -> list[Transaction]:
    seen: Counter[tuple] = Counter()
    out: list[Transaction] = []
    other = None
    for row in batch.rows:
        direction = row["direction"]
        if direction not in ("in", "out"):
            raise ValueError("A row has an unknown direction.")
        when = date.fromisoformat(row["date"])
        amount = Decimal(row["amount"])
        note = " ".join(mask_account_numbers(row.get("description") or "").split())[:MAX_NOTE]
        key = (when, direction, amount, note.lower())
        ledger_type = tags.ledger_type(direction, tags.row_tag(row))
        category = None
        if ledger_type == "expense":  # debits that are real spending get "Other"; credits none
            other = other or _other_category(batch.user)
            category = other
        out.append(
            Transaction(
                user_id=batch.user_id,
                category=category,
                txn_date=when,
                amount=amount,
                direction=direction,
                type=ledger_type,
                note=note,
                source="import",
                import_batch=batch,
                dedupe_hash=_hash(batch.user_id, when, direction, amount, note, seen[key]),
            )
        )
        seen[key] += 1
    return out


def _insert(chunk: list[Transaction]) -> list[Transaction]:
    return Transaction.objects.unscoped().bulk_create(chunk)


def on_commit(batch: ImportBatch) -> dict[str, int] | None:
    """Write all good rows of `batch` to the ledger. Runs inside the caller's transaction.
    Holdings batches return the created/replaced/skipped counts; bank batches return None."""
    if batch.kind != ImportBatch.BANK:
        from apps.investments.commit import commit_holdings  # SIP and stock (T-044)

        return commit_holdings(batch)
    txns = build_rows(batch)  # validate everything first: a bad row aborts before any insert
    new = new_rows(batch.user_id, txns)
    for start in range(0, len(new), CHUNK):
        _insert(new[start : start + CHUNK])
    from apps.salary.services import sync_matches  # T-119: check salary credits

    sync_matches(batch.user)
    return {"created": len(new), "duplicates": len(txns) - len(new)}


def _known_hashes(user_id, hashes: list[str]) -> set[str]:
    """Which of `hashes` are already in this user's ledger (never another user's)."""
    found: set[str] = set()
    for start in range(0, len(hashes), CHUNK):
        found.update(
            Transaction.objects.unscoped()
            .filter(user_id=user_id, dedupe_hash__in=hashes[start : start + CHUNK])
            .values_list("dedupe_hash", flat=True)
        )
    return found


def new_rows(user_id, txns: list[Transaction]) -> list[Transaction]:
    """T-101 (FR-11): drop rows whose fingerprint is already in the user's ledger."""
    known = _known_hashes(user_id, [t.dedupe_hash for t in txns])
    return [t for t in txns if t.dedupe_hash not in known]


def duplicate_rows(batch: ImportBatch) -> int:
    """How many staged rows are already imported (shown on the preview before confirm)."""
    if batch.kind != ImportBatch.BANK or not batch.rows:
        return 0
    txns = build_rows(batch)
    return len(txns) - len(new_rows(batch.user_id, txns))


def earlier_import(batch: ImportBatch) -> ImportBatch | None:
    """The user's most recent committed import of byte-identical file content, if any."""
    return (
        ImportBatch.objects.for_user(batch.user)
        .filter(file_sha256=batch.file_sha256, kind=batch.kind, status=ImportBatch.COMMITTED)
        .exclude(pk=batch.pk)
        .order_by("-committed_at")
        .first()
    )
