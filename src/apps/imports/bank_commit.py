"""Bank import commit (T-039, FR-7, FR-12, FR-22). OWNER: Track B.

`on_commit` is called by services.confirm_batch INSIDE its transaction.atomic block, after the
batch is locked and checked, before the status flips. It writes every good staged row to the
ledger. Any exception propagates, so the batch, the ledger rows and the file all stay as they
were (all-or-nothing). Rows with errors were never staged as good rows, so they are skipped.

Rules: credits are income (refunds and bank interest too); debits are spending; rows tagged
`transfer` or `investment` (see tags.py) get that ledger type and so are not spending.
Spending rows get the user's default category "Other". Account numbers in the note are masked
by masking.py (the one masking rule): only the last 4 digits are kept.
Dedupe (FR-11) is a Should, deferred to T-101: the hash is stored but nothing is skipped.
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
    for start in range(0, len(txns), CHUNK):
        _insert(txns[start : start + CHUNK])
    return None
