"""Bank import commit (T-039, FR-7, FR-12, FR-22). OWNER: Track B.

`on_commit` is called by services.confirm_batch INSIDE its transaction.atomic block, after the
batch is locked and checked, before the status flips. It writes every good staged row to the
ledger. Any exception propagates, so the batch, the ledger rows and the file all stay as they
were (all-or-nothing). Rows with errors were never staged as good rows, so they are skipped.

Rules: credits are income (refunds and bank interest too); debits are spending; rows tagged
`transfer` or `investment` (see tags.py) get that ledger type and so are not spending.
Only the last 4 digits of a long digit run (an account number) are kept in the note.
Dedupe (FR-11) is a Should, deferred to T-101: the hash is stored but nothing is skipped.
Nothing here logs amounts, notes or file contents.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from datetime import date
from decimal import Decimal

from apps.ledger.models import Transaction

from . import tags
from .models import ImportBatch

CHUNK = 500  # rows per INSERT; failing in any chunk rolls back the earlier ones
MAX_NOTE = 200  # Transaction.note length
_LONG_DIGITS = re.compile(r"\d{5,}")


def mask_digits(text: str) -> str:
    """Keep only the last 4 digits of any run of 5+ digits (account numbers, card numbers)."""
    return _LONG_DIGITS.sub(lambda m: "X" * (len(m.group()) - 4) + m.group()[-4:], text)


def _hash(user_id, when: date, direction: str, amount: Decimal, note: str, nth: int) -> str:
    """Stable per-row fingerprint for later duplicate detection (T-101). `nth` separates two
    genuinely identical rows inside one file."""
    raw = (
        f"{user_id}|{when.isoformat()}|{direction}|{amount}|{' '.join(note.lower().split())}|{nth}"
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def build_rows(batch: ImportBatch) -> list[Transaction]:
    seen: Counter[tuple] = Counter()
    out: list[Transaction] = []
    for row in batch.rows:
        direction = row["direction"]
        if direction not in ("in", "out"):
            raise ValueError("A row has an unknown direction.")
        when = date.fromisoformat(row["date"])
        amount = Decimal(row["amount"])
        note = " ".join(mask_digits(row.get("description") or "").split())[:MAX_NOTE]
        key = (when, direction, amount, note.lower())
        out.append(
            Transaction(
                user_id=batch.user_id,
                txn_date=when,
                amount=amount,
                direction=direction,
                type=tags.ledger_type(direction, tags.row_tag(row)),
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


def on_commit(batch: ImportBatch) -> None:
    """Write all good rows of `batch` to the ledger. Runs inside the caller's transaction."""
    if batch.kind != ImportBatch.BANK:
        return  # SIP and stock batches have their own commit (S6)
    txns = build_rows(batch)  # validate everything first: a bad row aborts before any insert
    for start in range(0, len(txns), CHUNK):
        _insert(txns[start : start + CHUNK])
