"""Bank import commit. OWNER: Track B (T-039). Seam placeholder from T-116.

`on_commit` is called by services.confirm_batch INSIDE its transaction.atomic block, after the
batch is locked and checked, before the status flips. Raise to roll everything back
(all-or-nothing, FR-22). Track B fills this in (ledger rows, income and transfer tags)."""

from .models import ImportBatch


def on_commit(batch: ImportBatch) -> None:
    """STUB (T-116): does nothing yet."""
    return None
