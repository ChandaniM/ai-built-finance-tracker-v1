"""Row tags for bank imports (T-039). OWNER: Track B.

CONTRACT with the preview screen (Track A, T-036): a staged row in `ImportBatch.rows` may carry
an optional key `"tag"` with one of the values below. No key (or "") means "untagged":
credits become income, debits become spending. Anything else is refused at commit time, which
rolls the whole commit back (a typo must never silently change totals).
"""

from __future__ import annotations

TRANSFER = "transfer"  # money moved between the user's own accounts: not income, not spending
INVESTMENT = "investment"  # SIP and similar purchases: not spending (FR-16, OQ 14)
VALID_TAGS = {TRANSFER, INVESTMENT}


class BadTag(ValueError):
    """A staged row carries a tag this version does not know."""


def row_tag(row: dict) -> str:
    tag = row.get("tag") or ""
    if tag and tag not in VALID_TAGS:
        raise BadTag("A row has an unknown tag.")  # never echo row contents
    return tag


def ledger_type(direction: str, tag: str) -> str:
    """Ledger `type` for a staged row. Credits are income (refunds and bank interest too, Owner
    decision 2026-12-01); debits are expenses; tags override."""
    if tag:
        return tag
    return "income" if direction == "in" else "expense"
