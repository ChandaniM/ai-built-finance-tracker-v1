"""Generic CSV and XLSX bank-statement parser (T-033, FR-7, FR-10, arch s.5 steps 3 and 5).

- CSV: stdlib `csv`. XLSX: openpyxl read-only with `data_only=True` (cached values only; formulas
  are never evaluated) and defusedxml (openpyxl uses it automatically when installed; asserted
  below, and covered by a test).
- Bad rows never stop the parse. They become `ParseError` entries with the data-row number
  (first row under the header is 1) and the column name. Messages never echo cell values.
- Nothing here logs. Nothing here touches the database or disk.
- No column-mapping UI yet (S4): columns are recognised by header name only.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import openpyxl
import openpyxl.xml
from openpyxl import load_workbook

from .safety import CheckedUpload, UploadRejected, decode_text, max_rows

if not openpyxl.xml.DEFUSEDXML:  # pragma: no cover - guarded by a test as well
    raise RuntimeError("defusedxml must be installed so openpyxl parses XML safely")

MAX_COLUMNS = 50
MAX_ERRORS_KEPT = 1000
MAX_DESCRIPTION = 255
MAX_AMOUNT = Decimal("999999999999.99")  # fits numeric(14, 2)

# Canonical column -> accepted header names (lower case, punctuation folded to single spaces).
ALIASES: dict[str, set[str]] = {
    "date": {"date", "txn date", "transaction date", "value date", "posting date"},
    "description": {
        "description",
        "narration",
        "particulars",
        "details",
        "remarks",
        "transaction remarks",
    },
    "debit": {"debit", "debit amount", "withdrawal", "withdrawals", "withdrawal amt", "dr"},
    "credit": {"credit", "credit amount", "deposit", "deposits", "deposit amt", "cr"},
}
IGNORED = {"balance", "closing balance", "running balance", "sr no", "s no", "ref no", "chq no"}
LABELS = {"date": "Date", "description": "Description", "debit": "Debit", "credit": "Credit"}
DATE_FORMATS = ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%b-%Y", "%d %b %Y")
_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
_NUMBER = re.compile(r"^\d+(\.\d+)?$")


@dataclass(frozen=True)
class ParseError:
    row: int | None  # data-row number (header excluded); None = a header/column problem
    column: str
    reason: str

    def as_dict(self) -> dict:
        return {"row": self.row, "column": self.column, "reason": self.reason}


@dataclass
class ParseResult:
    rows: list[dict] = field(default_factory=list)  # good rows, JSON-safe
    errors: list[ParseError] = field(default_factory=list)  # first MAX_ERRORS_KEPT only
    error_count: int = 0
    data_rows: int = 0  # non-blank data rows seen
    column_mapping: dict[str, str] = field(default_factory=dict)  # canonical -> header text

    @property
    def row_errors(self) -> list[dict]:
        return [e.as_dict() for e in self.errors]

    def add_error(self, row: int | None, column: str, reason: str) -> None:
        self.error_count += 1
        if len(self.errors) < MAX_ERRORS_KEPT:
            self.errors.append(ParseError(row, column, reason))


def _fold(header: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(header or "").lower()).strip()


def _blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


# ---------- reading the raw table ----------


def _read_csv(data: bytes) -> list[list[object]]:
    text = decode_text(data)
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows: list[list[object]] = []
    seen = 0
    try:
        for raw in csv.reader(io.StringIO(text), dialect):
            if not rows:  # header: first non-empty line
                if any(c.strip() for c in raw):
                    rows.append(list(raw[:MAX_COLUMNS]))
                continue
            rows.append(list(raw[:MAX_COLUMNS]))
            if any(c.strip() for c in raw):
                seen += 1
                if seen > max_rows():
                    raise UploadRejected(_too_many())
    except csv.Error as exc:
        raise UploadRejected("That CSV file could not be read (malformed quoting).") from exc
    return rows


def _read_xlsx(data: bytes) -> list[list[object]]:
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 - any library error means "not a readable XLSX"
        raise UploadRejected("That spreadsheet could not be read. Save it again as .xlsx.") from exc
    rows: list[list[object]] = []
    seen = 0
    try:
        if not wb.worksheets:
            raise UploadRejected("That spreadsheet has no sheets.")
        for raw in wb.worksheets[0].iter_rows(values_only=True):
            cells = list(raw[:MAX_COLUMNS])
            if not rows:
                if any(not _blank(c) for c in cells):
                    rows.append(cells)
                continue
            rows.append(cells)
            if any(not _blank(c) for c in cells):
                seen += 1
                if seen > max_rows():
                    raise UploadRejected(_too_many())
    except UploadRejected:
        raise
    except Exception as exc:  # noqa: BLE001
        raise UploadRejected("That spreadsheet could not be read. Save it again as .xlsx.") from exc
    finally:
        wb.close()
    return rows


def _too_many() -> str:
    return f"That statement has more than {max_rows():,} rows. The limit is {max_rows():,}."


# ---------- cell conversion ----------


def _to_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(text, fmt).date()  # noqa: DTZ007 - dates only
            except ValueError:
                continue
    return None


def _to_amount(value: object) -> tuple[Decimal | None, str]:
    """Return (amount, problem). Problem is "" when fine; messages never echo the value."""
    if isinstance(value, bool):
        return None, "Not a number"
    if isinstance(value, int | float):
        text = repr(value) if isinstance(value, float) else str(value)
    else:
        text = str(value).strip()
        text = re.sub(r"(?i)(₹|rs\.?|inr)", "", text).replace(",", "").replace(" ", "")
    if text.startswith("-"):
        return None, "Must not be negative"
    if not _NUMBER.match(text):
        return None, "Not a number"
    try:
        amount = Decimal(text)
    except InvalidOperation:
        return None, "Not a number"
    if amount != amount.quantize(Decimal("0.01")):
        return None, "More than 2 decimal places"
    if amount > MAX_AMOUNT:
        return None, "Too large"
    return amount.quantize(Decimal("0.01")), ""


# ---------- bank statement ----------


def parse_statement(upload: CheckedUpload) -> ParseResult:
    """Parse a checked bank statement. Raises UploadRejected for unreadable or over-cap files."""
    table = _read_csv(upload.data) if upload.fmt == "csv" else _read_xlsx(upload.data)
    result = ParseResult()
    if not table:
        result.add_error(None, "(file)", "The file has no header row")
        return result

    header = table[0]
    index: dict[str, int] = {}
    for pos, cell in enumerate(header):
        folded = _fold(cell)
        canon = next((k for k, names in ALIASES.items() if folded in names), None)
        if canon and canon not in index:
            index[canon] = pos
        elif folded and folded not in IGNORED:
            result.add_error(None, str(cell).strip()[:60], "Column not recognised; it is ignored")
    result.column_mapping = {k: str(header[v]).strip() for k, v in index.items()}
    missing = [k for k in LABELS if k not in index]
    for key in missing:
        result.add_error(None, LABELS[key], "Required column not found in the header row")
    if missing:
        return result  # nothing can be read without these; no column-mapping UI until S4

    for n, raw in enumerate(table[1:], start=1):
        cells = list(raw) + [None] * (len(header) - len(raw))
        if all(_blank(c) for c in cells):
            continue
        result.data_rows += 1
        row = _parse_row(n, cells, index, result)
        if row:
            result.rows.append(row)
    return result


def _parse_row(n: int, cells: list, index: dict[str, int], result: ParseResult) -> dict | None:
    ok = True
    when = _to_date(cells[index["date"]]) if not _blank(cells[index["date"]]) else None
    if when is None:
        result.add_error(n, "Date", "Not a valid date (use dd/mm/yyyy)")
        ok = False

    amounts: dict[str, Decimal] = {}
    for key in ("debit", "credit"):
        cell = cells[index[key]]
        if _blank(cell):
            continue
        amount, problem = _to_amount(cell)
        if amount is None:
            result.add_error(n, LABELS[key], problem)
            ok = False
        elif amount == 0:
            result.add_error(n, LABELS[key], "Must be above zero")
            ok = False
        else:
            amounts[key] = amount
    if ok and len(amounts) == 2:
        result.add_error(n, "Debit/Credit", "Both Debit and Credit are filled; only one is allowed")
        ok = False
    elif ok and not amounts:
        result.add_error(n, "Debit/Credit", "Both Debit and Credit are empty")
        ok = False
    if not ok or when is None:
        return None

    description = cells[index["description"]]
    description = "" if description is None else _CTRL.sub(" ", str(description)).strip()
    direction, amount = (
        ("out", amounts["debit"]) if "debit" in amounts else ("in", amounts["credit"])
    )
    return {
        "row": n,
        "date": when.isoformat(),
        "description": description[:MAX_DESCRIPTION],
        "direction": direction,
        "amount": str(amount),
    }
