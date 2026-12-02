"""Holdings import commit (T-044, FR-8, FR-9, FR-22).

Called by `imports.bank_commit.on_commit` for SIP and stock batches, INSIDE the confirm
transaction: any exception rolls back every holding written so far (all-or-nothing).
Holdings are snapshots (decisions.md): each row goes through `upsert_holding`, so a later
file replaces the earlier row and an older file never overwrites a newer one.
Every staged row must carry "as_of" (the screen fills it in before confirming).
"""

from __future__ import annotations

import hashlib
from datetime import date
from decimal import Decimal

from .services import upsert_holding


def dedupe_hash(user_id, asset_type: str, name: str, as_of: date, units, invested, current) -> str:
    raw = f"{user_id}|{asset_type}|{' '.join(name.lower().split())}|{as_of.isoformat()}"
    raw += f"|{units}|{invested}|{current}"
    return hashlib.sha256(raw.encode()).hexdigest()


def commit_holdings(batch) -> dict[str, int]:
    counts = {"created": 0, "replaced": 0, "skipped": 0}
    for row in batch.rows:
        if not row.get("as_of"):
            raise ValueError("A holding row has no as-of date.")
        as_of = date.fromisoformat(row["as_of"])
        units, invested, current = (Decimal(row[k]) for k in ("units", "invested", "current"))
        outcome = upsert_holding(
            batch.user,
            as_of_date=as_of,
            asset_type=row["asset_type"],
            name_or_symbol=row["name"],
            units_or_qty=units,
            invested_amount=invested,
            current_value=current,
            import_batch=batch,
            dedupe_hash=dedupe_hash(
                batch.user_id, row["asset_type"], row["name"], as_of, units, invested, current
            ),
        )
        counts[outcome] += 1
    return counts
