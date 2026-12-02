"""Shared steps for the SIP and stock parsers. Reuses the bank parser's safety-checked readers
(CSV via stdlib, XLSX read-only with data_only and defusedxml, row cap, amount rules); nothing
is copied. Messages never echo cell values. Nothing here logs or touches the database."""

from __future__ import annotations

import re
from collections.abc import Callable
from decimal import Decimal, InvalidOperation

from apps.imports.parser import (
    _CTRL,
    ParseResult,
    _blank,
    _fold,
    _read_csv,
    _read_xlsx,
    _to_amount,
    _to_date,
)
from apps.imports.safety import CheckedUpload

MAX_NAME = 120
MAX_QTY = Decimal("99999999999999.9999")  # fits numeric(18, 4)
_NUMBER = re.compile(r"^\d+(\.\d+)?$")

__all__ = ["ParseResult", "map_header", "read_rows", "to_amount", "to_name", "to_quantity"]


def read_rows(upload: CheckedUpload) -> list[list[object]]:
    return _read_csv(upload.data) if upload.fmt == "csv" else _read_xlsx(upload.data)


def map_header(
    table: list[list[object]],
    aliases: dict[str, set[str]],
    labels: dict[str, str],
    required: list[str],
    result: ParseResult,
    ignored: set[str] = frozenset(),  # type: ignore[assignment]
) -> dict[str, int] | None:
    """Match header cells to canonical columns. Returns None (errors recorded) if a required
    column is missing."""
    header = table[0]
    index: dict[str, int] = {}
    for pos, cell in enumerate(header):
        folded = _fold(cell)
        canon = next((k for k, names in aliases.items() if folded in names), None)
        if canon and canon not in index:
            index[canon] = pos
        elif folded and folded not in ignored:
            result.add_error(None, str(cell).strip()[:60], "Column not recognised; it is ignored")
    result.column_mapping = {k: str(header[v]).strip() for k, v in index.items()}
    missing = [k for k in required if k not in index]
    for key in missing:
        result.add_error(None, labels[key], "Required column not found in the header row")
    return None if missing else index


def to_amount(value: object) -> tuple[Decimal | None, str]:
    return _to_amount(value)  # rupees, 2 decimals, not negative, capped


def to_quantity(value: object) -> tuple[Decimal | None, str]:
    """Units or share count: above zero, up to 4 decimals. Fund units often have 3."""
    if isinstance(value, bool):
        return None, "Not a number"
    text = repr(value) if isinstance(value, float) else str(value).strip()
    text = text.replace(",", "").replace(" ", "")
    if text.startswith("-"):
        return None, "Must not be negative"
    if not _NUMBER.match(text):
        return None, "Not a number"
    try:
        qty = Decimal(text)
    except InvalidOperation:
        return None, "Not a number"
    if qty != qty.quantize(Decimal("0.0001")):
        return None, "More than 4 decimal places"
    if qty <= 0:
        return None, "Must be above zero"
    if qty > MAX_QTY:
        return None, "Too large"
    return qty.quantize(Decimal("0.0001")), ""


AS_OF_ALIASES = {"as of date", "as of", "as on", "statement date", "valuation date", "date"}


def read_as_of(n: int, cells: list, index: dict[str, int], result: ParseResult) -> tuple[bool, str]:
    """Optional "as of" column (T-044). Returns (ok, iso date or ""). A blank cell or no column
    gives (True, "") and the import screen asks for one date instead."""
    if "as_of" not in index or _blank(cells[index["as_of"]]):
        return True, ""
    when = _to_date(cells[index["as_of"]])
    if when is None:
        result.add_error(n, "As of date", "Not a valid date (use dd/mm/yyyy)")
        return False, ""
    return True, when.isoformat()


def to_name(value: object) -> str:
    return "" if _blank(value) else _CTRL.sub(" ", str(value)).strip()[:MAX_NAME]


def blank(value: object) -> bool:
    return _blank(value)


def parse_table(
    upload: CheckedUpload,
    aliases: dict[str, set[str]],
    labels: dict[str, str],
    required: list[str],
    ignored: set[str],
    row_parser: Callable[[int, list, dict[str, int], ParseResult], dict | None],
) -> ParseResult:
    table = read_rows(upload)
    result = ParseResult()
    if not table:
        result.add_error(None, "(file)", "The file has no header row")
        return result
    index = map_header(table, aliases, labels, required, result, ignored)
    if index is None:
        return result
    width = len(table[0])
    for n, raw in enumerate(table[1:], start=1):
        cells = list(raw) + [None] * (width - len(raw))
        if all(_blank(c) for c in cells):
            continue
        result.data_rows += 1
        row = row_parser(n, cells, index, result)
        if row:
            result.rows.append(row)
    return result
