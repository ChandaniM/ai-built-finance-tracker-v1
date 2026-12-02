"""Stock holdings parser (T-043, FR-9, FR-10): symbol, quantity, buy price, current price or value.

Output rows carry invested = quantity x buy price and current = quantity x current price (or the
Current Value column as given). Buy price 0 is allowed (bonus shares); the P/L maths guards it.
Same safety and error behaviour as the bank parser (`parser.py`, whose readers it reuses).
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from apps.investments import parsing
from apps.investments.parsing import ParseResult

from .safety import CheckedUpload

ALIASES: dict[str, set[str]] = {
    "symbol": {"symbol", "stock", "stock name", "scrip", "ticker", "instrument"},
    "qty": {"quantity", "qty", "shares", "no of shares"},
    "buy": {"buy price", "avg buy price", "average price", "avg cost", "purchase price"},
    "price": {"current price", "ltp", "market price", "last price", "price"},
    "value": {"current value", "market value", "present value"},
    "as_of": parsing.AS_OF_ALIASES,  # optional
}
LABELS = {
    "symbol": "Symbol",
    "qty": "Quantity",
    "buy": "Buy Price",
    "price": "Current Price",
    "value": "Current Value",
}
HEADERS = ["Symbol", "Quantity", "Buy Price", "Current Price"]
FILENAME = "stock-holdings-template.csv"
RULES = [
    "One row per stock. Quantity, Buy Price and Current Price are plain numbers.",
    "Instead of Current Price you may give Current Value (the total for that row).",
    "Quantity can have up to 4 decimals; prices up to 2 decimals.",
    "Keep it under 10 MB and 20,000 rows. Save as CSV or XLSX.",
]
_TWO = Decimal("0.01")


def template_csv() -> str:
    """Header row only: no example data, so nothing can be imported by accident."""
    return ",".join(HEADERS) + "\r\n"


def parse_stock(upload: CheckedUpload) -> ParseResult:
    """Raises UploadRejected for unreadable or over-cap files."""
    return parsing.parse_table(upload, ALIASES, LABELS, ["symbol", "qty", "buy"], set(), _parse_row)


def _parse_row(n: int, cells: list, index: dict[str, int], result: ParseResult) -> dict | None:
    if "price" not in index and "value" not in index:
        # Header-level problem, reported once per row would be noise: report on row 1 only.
        if n == 1:
            result.add_error(None, "Current Price", "Needs a Current Price or Current Value column")
        return None
    ok = True
    symbol = parsing.to_name(cells[index["symbol"]])
    if not symbol:
        result.add_error(n, LABELS["symbol"], "Symbol is empty")
        ok = False
    qty, problem = _need(cells[index["qty"]], parsing.to_quantity)
    if qty is None:
        result.add_error(n, LABELS["qty"], problem)
        ok = False
    buy, problem = _need(cells[index["buy"]], parsing.to_amount)
    if buy is None:
        result.add_error(n, LABELS["buy"], problem)
        ok = False
    column = "price" if "price" in index else "value"
    now, problem = _need(cells[index[column]], parsing.to_amount)
    if now is None:
        result.add_error(n, LABELS[column], problem)
        ok = False
    date_ok, as_of = parsing.read_as_of(n, cells, index, result)
    if not (ok and date_ok):
        return None
    invested = (qty * buy).quantize(_TWO, rounding=ROUND_HALF_UP)
    current = (qty * now).quantize(_TWO, rounding=ROUND_HALF_UP) if column == "price" else now
    row = {
        "row": n,
        "asset_type": "stock",
        "name": symbol,
        "units": str(qty),
        "invested": str(invested),
        "current": str(current),
    }
    if as_of:
        row["as_of"] = as_of
    return row


def _need(cell: object, convert):
    if parsing.blank(cell):
        return None, "Is empty"
    return convert(cell)
