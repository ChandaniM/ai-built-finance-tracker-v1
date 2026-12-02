"""SIP statement parser (T-042, FR-8, FR-10): fund name, units, invested amount, current value.

Same safety and error behaviour as the bank parser (`parser.py`, whose readers it reuses):
bad rows become row-numbered errors and never stop the parse; messages never echo cell values.
The statement date is not in the file: the import flow (T-044) supplies as_of_date.
"""

from __future__ import annotations

from apps.investments import parsing
from apps.investments.parsing import ParseResult

from .safety import CheckedUpload

ALIASES: dict[str, set[str]] = {
    "name": {"fund name", "fund", "scheme name", "scheme", "name"},
    "units": {"units", "unit", "units held", "unit balance", "closing units"},
    "invested": {"invested amount", "invested", "amount invested", "cost", "cost value"},
    "current": {"current value", "market value", "present value", "value", "current amount"},
    "as_of": parsing.AS_OF_ALIASES,  # optional
}
LABELS = {
    "name": "Fund Name",
    "units": "Units",
    "invested": "Invested Amount",
    "current": "Current Value",
}
HEADERS = [LABELS[k] for k in ("name", "units", "invested", "current")]
FILENAME = "sip-statement-template.csv"
RULES = [
    "One row per fund. Units, Invested Amount and Current Value are plain numbers.",
    "Units can have up to 4 decimals; amounts up to 2 decimals.",
    "Commas, a rupee sign and Rs are accepted in amounts.",
    "Keep it under 10 MB and 20,000 rows. Save as CSV or XLSX.",
]


def template_csv() -> str:
    """Header row only: no example data, so nothing can be imported by accident."""
    return ",".join(HEADERS) + "\r\n"


def parse_sip(upload: CheckedUpload) -> ParseResult:
    """Raises UploadRejected for unreadable or over-cap files."""
    return parsing.parse_table(upload, ALIASES, LABELS, list(LABELS), set(), _parse_row)


# LABELS lists the required columns only; "As of date" is optional (a date column in the file).


def _parse_row(n: int, cells: list, index: dict[str, int], result: ParseResult) -> dict | None:
    ok = True
    name = parsing.to_name(cells[index["name"]])
    if not name:
        result.add_error(n, LABELS["name"], "Fund name is empty")
        ok = False
    units, problem = _need(cells[index["units"]], parsing.to_quantity)
    if units is None:
        result.add_error(n, LABELS["units"], problem)
        ok = False
    amounts = {}
    for key in ("invested", "current"):
        value, problem = _need(cells[index[key]], parsing.to_amount)
        if value is None:
            result.add_error(n, LABELS[key], problem)
            ok = False
        amounts[key] = value
    date_ok, as_of = parsing.read_as_of(n, cells, index, result)
    if not (ok and date_ok):
        return None
    row = {
        "row": n,
        "asset_type": "mutual_fund",
        "name": name,
        "units": str(units),
        "invested": str(amounts["invested"]),
        "current": str(amounts["current"]),
    }
    if as_of:
        row["as_of"] = as_of
    return row


def _need(cell: object, convert):
    if parsing.blank(cell):
        return None, "Is empty"
    return convert(cell)
