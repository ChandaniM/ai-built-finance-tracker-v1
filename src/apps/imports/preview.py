"""Preview logic (T-036, FR-7, FR-10, arch s.5 step 6). OWNER: Track A.

Read-only: builds what the preview screen shows from the staged batch. Saves nothing and never
touches the ledger. Descriptions are shown with account numbers masked (T-041).

Confirm-with-errors (Owner decision 2026-12-01): when some rows would be skipped, the screen
offers only "Import N rows, skip M" behind a required acknowledgement. The POST contract for the
confirm view (Track B, `imports:bank_confirm`) is `ACK_FIELD` = "acknowledge_skip", required
whenever `skipped_rows(batch) > 0`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.core.paginator import Paginator

from . import mapping
from .masking import mask_account_numbers
from .models import ImportBatch

ACK_FIELD = "acknowledge_skip"
PAGE_SIZE = 50
SHOW_ALL, SHOW_PROBLEMS = "all", "problems"


@dataclass(frozen=True)
class PreviewRow:
    row: int
    date: str  # dd/mm/yyyy
    description: str  # account numbers masked
    direction: str  # "out" | "in"
    amount: Decimal


def skipped_rows(batch: ImportBatch) -> int:
    """How many data rows would be skipped (a row with two problems counts once).
    Exact from the stored list; when that list was capped, the file is re-read for the count."""
    stored = {e["row"] for e in batch.row_errors if e.get("row") is not None}
    capped = batch.error_count > len(batch.row_errors)
    if not capped:
        return len(stored)
    try:
        table = mapping.read_table(batch)
        chosen = mapping._positions_for(mapping.headers_of(table), batch.column_mapping)
        if len(chosen) == len(mapping.FIELDS):
            result = mapping.parse_with(table, chosen)
            return result.data_rows - len(result.rows)
    except mapping.MappingProblem:
        pass
    return max(len(stored), batch.error_count - len(column_problems(batch)))  # best bound


def column_problems(batch: ImportBatch) -> list[dict]:
    return [e for e in batch.row_errors if e.get("row") is None]


def row_problems(batch: ImportBatch) -> list[dict]:
    return [e for e in batch.row_errors if e.get("row") is not None]


def _to_row(raw: dict) -> PreviewRow:
    when = date.fromisoformat(raw["date"])
    return PreviewRow(
        row=raw["row"],
        date=when.strftime("%d/%m/%Y"),
        description=mask_account_numbers(raw.get("description", "")),
        direction=raw["direction"],
        amount=Decimal(raw["amount"]),
    )


def build(batch: ImportBatch, show: str = SHOW_ALL, page: int | str = 1) -> dict:
    """Template context for the preview screen."""
    show = show if show in (SHOW_ALL, SHOW_PROBLEMS) else SHOW_ALL
    skipped = skipped_rows(batch)
    ready = batch.row_count
    pager = Paginator(batch.rows, PAGE_SIZE)
    page_obj = pager.get_page(page)
    total_out = sum(
        (Decimal(r["amount"]) for r in batch.rows if r["direction"] == "out"), Decimal()
    )
    total_in = sum((Decimal(r["amount"]) for r in batch.rows if r["direction"] == "in"), Decimal())
    return {
        "active": "imports",
        "batch": batch,
        "show": show,
        "read_count": ready + skipped,
        "ready": ready,
        "skipped": skipped,
        # Track B's confirm view requires the acknowledgement whenever the batch has ANY problem
        # (error_count > 0), including a header-only "column not recognised" note. Match it.
        "needs_ack": batch.error_count > 0,
        "rows": [_to_row(r) for r in page_obj.object_list],
        "page_obj": page_obj,
        "row_problems": row_problems(batch),
        "column_problems": column_problems(batch),
        "total_out": total_out,
        "total_in": total_in,
        "ack_field": ACK_FIELD,
    }
