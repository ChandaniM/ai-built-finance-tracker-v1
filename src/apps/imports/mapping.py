"""Column mapping logic (T-035, FR-7, FR-10, arch s.5 steps 4 and 5). OWNER: Track A.

The upload view stages a batch from an automatic header guess. This module lets the user check
that guess: it re-reads the staged original, proposes a mapping (the user's last confirmed one if
its headers are present, else the header-name guess), validates the user's choice and re-parses
the file with it.

Nothing here touches the ledger. Nothing logs file names, contents or amounts.
Re-uses the Sprint 3 parser's table readers and row parser (private helpers, read-only use);
the parser file itself is frozen.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import parser
from .models import ImportBatch
from .parser import ParseResult
from .safety import UploadRejected
from .services import file_path

FIELDS: list[tuple[str, str]] = [
    ("date", "Date"),
    ("description", "Description"),
    ("debit", "Debit"),
    ("credit", "Credit"),
]
FIELD_LABELS = dict(FIELDS)
IGNORE = "-"
MAX_EXAMPLE = 40


class MappingProblem(Exception):
    """The staged file cannot be read again (already deleted, or no longer a valid table)."""


@dataclass
class Column:
    pos: int
    header: str
    example: str
    field: str  # canonical field, IGNORE ("-") or "" (no choice yet)
    known_ignored: bool  # e.g. Balance: recognised, not needed
    status: str = ""  # "matched" | "ignored" | "unknown"


def read_table(batch: ImportBatch) -> list[list[object]]:
    """Re-read the staged original. Raises MappingProblem if it is gone or unreadable."""
    if not batch.storage_key:
        raise MappingProblem("The original file is no longer stored. Upload it again.")
    path = file_path(batch.storage_key)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise MappingProblem("The original file is no longer stored. Upload it again.") from exc
    try:
        table = parser._read_csv(data) if batch.source_format == "csv" else parser._read_xlsx(data)
    except UploadRejected as exc:
        raise MappingProblem(str(exc)) from exc
    if not table:
        raise MappingProblem("The file has no header row.")
    return table


def headers_of(table: list[list[object]]) -> list[str]:
    return [str(c).strip() if c is not None else "" for c in table[0]]


def guess(headers: list[str]) -> dict[str, int]:
    """Header-name guess: canonical field -> column position (first match wins)."""
    found: dict[str, int] = {}
    for pos, header in enumerate(headers):
        folded = parser._fold(header)
        canon = next((k for k, names in parser.ALIASES.items() if folded in names), None)
        if canon and canon not in found:
            found[canon] = pos
    return found


def _positions_for(headers: list[str], saved: dict) -> dict[str, int]:
    """Translate a saved {field: header text} into positions in these headers (exact fold match)."""
    folded = [parser._fold(h) for h in headers]
    out: dict[str, int] = {}
    for field, text in saved.items():
        if field in FIELD_LABELS and isinstance(text, str) and parser._fold(text) in folded:
            pos = folded.index(parser._fold(text))
            if pos not in out.values():
                out[field] = pos
    return out


def saved_mapping(user, headers: list[str], exclude_id=None) -> dict[str, int]:
    """The user's last confirmed mapping, if the file has all the headers it used.
    "Confirmed" = from a committed import: only the user's explicit confirm stores it for later."""
    qs = ImportBatch.objects.for_user(user).filter(
        kind=ImportBatch.BANK, status=ImportBatch.COMMITTED
    )
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    last = qs.order_by("-committed_at").first()
    if not last or not last.column_mapping:
        return {}
    positions = _positions_for(headers, last.column_mapping)
    return positions if len(positions) == len(FIELDS) else {}


def proposed(batch: ImportBatch, headers: list[str]) -> dict[str, int]:
    """What to pre-select: the batch's own mapping when the user changed it, else the user's saved
    mapping, else the header-name guess."""
    auto = guess(headers)
    own = _positions_for(headers, batch.column_mapping)
    if own and own != auto:  # the user (or an earlier visit) chose something different
        return own
    return saved_mapping(batch.user, headers, exclude_id=batch.pk) or auto


def columns(table: list[list[object]], chosen: dict[str, int]) -> list[Column]:
    """One row per file column for the screen, with an example from the first data row."""
    headers = headers_of(table)
    sample = next(
        (r for r in table[1:] if any(not parser._blank(c) for c in r)),
        [],
    )
    by_pos = {pos: field for field, pos in chosen.items()}
    out: list[Column] = []
    for pos, header in enumerate(headers):
        raw = sample[pos] if pos < len(sample) else None
        example = "" if raw is None else str(raw).strip()[:MAX_EXAMPLE]
        known = parser._fold(header) in parser.IGNORED
        field = by_pos.get(pos, IGNORE if (known or not header) else "")
        col = Column(pos, header or f"(column {pos + 1})", example, field, known)
        col.status = "matched" if field in FIELD_LABELS else "ignored" if known else "unknown"
        out.append(col)
    return out


def validate_choice(posted: dict[str, str], count: int) -> tuple[dict[str, int], list[str]]:
    """Turn the form (col_<pos> -> field/"-"/"") into {field: pos}. Returns (mapping, problems)."""
    chosen: dict[str, int] = {}
    problems: list[str] = []
    for pos in range(count):
        value = posted.get(f"col_{pos}", "")
        if value not in FIELD_LABELS:
            continue
        if value in chosen:
            problems.append(
                f"{FIELD_LABELS[value]} is chosen for two columns. Pick one column for it."
            )
        else:
            chosen[value] = pos
    missing = [label for key, label in FIELDS if key not in chosen]
    if missing:
        problems.insert(0, "Still needed: " + ", ".join(missing) + ".")
    return chosen, problems


def parse_with(table: list[list[object]], chosen: dict[str, int]) -> ParseResult:
    """Parse the data rows with an explicit mapping (all four fields present)."""
    headers = table[0]
    result = ParseResult()
    result.column_mapping = {k: str(headers[v]).strip() for k, v in chosen.items()}
    used = set(chosen.values())
    for pos, cell in enumerate(headers):
        folded = parser._fold(cell)
        if pos not in used and folded and folded not in parser.IGNORED:
            result.add_error(None, str(cell).strip()[:60], "Column not recognised; it is ignored")
    for n, raw in enumerate(table[1:], start=1):
        cells = list(raw) + [None] * (len(headers) - len(raw))
        if all(parser._blank(c) for c in cells):
            continue
        result.data_rows += 1
        row = parser._parse_row(n, cells, chosen, result)
        if row:
            result.rows.append(row)
    return result


def save_to_batch(batch: ImportBatch, result: ParseResult) -> None:
    """Store the re-parse on the (locked, still pending) batch."""
    # B-5: keep saved tags for rows that still exist (same row number, date, direction, amount).
    old = {
        r["row"]: (r["date"], r["direction"], r["amount"], r["tag"])
        for r in (batch.rows or [])
        if r.get("tag")
    }
    for r in result.rows:
        kept = old.get(r["row"])
        if kept and kept[:3] == (r["date"], r["direction"], r["amount"]):
            r["tag"] = kept[3]
    batch.column_mapping = result.column_mapping
    batch.rows = result.rows
    batch.row_errors = result.row_errors
    batch.row_count = len(result.rows)
    batch.error_count = result.error_count
    batch.save(update_fields=["column_mapping", "rows", "row_errors", "row_count", "error_count"])
