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

from . import bank_commit, mapping, tags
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
    tag: str = ""  # "" (spending/income) | tags.TRANSFER | tags.INVESTMENT
    field: str = ""  # name of this row's tag control in the form


TAG_PREFIX = "tag_"
TAG_CHOICES = (
    ("", "Spending/Income"),
    (tags.TRANSFER, "Transfer between my accounts"),
    (tags.INVESTMENT, "Investment purchase"),
)


class BadTagChoice(ValueError):
    """The form posted a tag value this screen does not offer."""


def apply_tags(batch: ImportBatch, posted) -> int:
    """Save the posted per-row tags (`tag_<row>` fields) into the staged rows. Only rows whose
    field is present are touched, so a paged form never clears rows on other pages. Returns how
    many rows changed. Raises BadTagChoice (nothing saved) on an unknown value."""
    allowed = {value for value, _ in TAG_CHOICES}
    changes: dict[int, str] = {}
    for key in posted:
        if not key.startswith(TAG_PREFIX):
            continue
        value = posted.get(key, "")
        if value not in allowed:
            raise BadTagChoice
        try:
            changes[int(key[len(TAG_PREFIX) :])] = value
        except ValueError as exc:
            raise BadTagChoice from exc
    changed = 0
    for raw in batch.rows:
        if raw["row"] in changes and (raw.get("tag") or "") != changes[raw["row"]]:
            if changes[raw["row"]]:
                raw["tag"] = changes[raw["row"]]
            else:
                raw.pop("tag", None)
            changed += 1
    if changed:
        batch.save(update_fields=["rows"])
    return changed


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


IGNORED_REASON = "Column not recognised"


def column_problems(batch: ImportBatch) -> list[dict]:
    """Header-level problems that matter (not merely an ignored column)."""
    return [
        e
        for e in batch.row_errors
        if e.get("row") is None and not e.get("reason", "").startswith(IGNORED_REASON)
    ]


def ignored_columns(batch: ImportBatch) -> list[dict]:
    """Columns we do not use. A note, not a problem: no row is skipped."""
    return [
        e
        for e in batch.row_errors
        if e.get("row") is None and e.get("reason", "").startswith(IGNORED_REASON)
    ]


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
        tag=raw.get("tag") or "",
        field=f"{TAG_PREFIX}{raw['row']}",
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
    # What the ledger will count (same rule as tags.ledger_type): untagged debits are spending,
    # untagged credits are income; tagged rows are neither.
    spending = sum(
        (Decimal(r["amount"]) for r in batch.rows if r["direction"] == "out" and not r.get("tag")),
        Decimal(),
    )
    income = sum(
        (Decimal(r["amount"]) for r in batch.rows if r["direction"] == "in" and not r.get("tag")),
        Decimal(),
    )
    set_aside = {
        t: sum((Decimal(r["amount"]) for r in batch.rows if r.get("tag") == t), Decimal())
        for t in tags.VALID_TAGS
    }
    earlier = bank_commit.earlier_import(batch)
    return {
        "already_imported": bank_commit.duplicate_rows(batch),  # T-101
        "earlier_import": earlier,
        "tag_choices": TAG_CHOICES,
        "spending": spending,
        "income": income,
        "transfer_total": set_aside[tags.TRANSFER],
        "investment_total": set_aside[tags.INVESTMENT],
        "tagged_count": sum(1 for r in batch.rows if r.get("tag")),
        "active": "imports",
        "batch": batch,
        "show": show,
        "read_count": ready + skipped,
        "ready": ready,
        "skipped": skipped,
        # One rule with bank_confirm (CEO, S4): acknowledgement iff rows would be skipped.
        "needs_ack": skipped > 0,
        "rows": [_to_row(r) for r in page_obj.object_list],
        "page_obj": page_obj,
        "row_problems": row_problems(batch),
        "column_problems": column_problems(batch),
        "ignored_columns": ignored_columns(batch),
        "total_out": total_out,
        "total_in": total_in,
        "ack_field": ACK_FIELD,
    }
