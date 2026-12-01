"""T-043, T-046: stock parser against tests/fixtures/README.md hand-calculated totals.

FAKEA 10 x 100.00 = 1,000.00 / 10 x 115.00 = 1,150.00
FAKEB 50 x 200.00 = 10,000.00 / 50 x 180.00 = 9,000.00
FAKEC 7 x 1,234.50 = 8,641.50 / 7 x 1,300.25 = 9,101.75
Total invested 19,641.50; current 19,251.75.
"""

from decimal import Decimal
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.imports.parser_stock import parse_stock, template_csv

FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"
D = Decimal


def parse_bytes(name: str, data: bytes):
    from apps.imports.safety import check_upload

    return parse_stock(check_upload(SimpleUploadedFile(name, data)))


def parse_csv_text(text: str):
    return parse_bytes("s.csv", text.encode())


@pytest.mark.parametrize("name", ["stock_holdings.csv", "stock_holdings.xlsx"])
def test_fixture_totals_match_readme(name):
    result = parse_bytes(name, (FIXTURES / name).read_bytes())
    assert result.error_count == 0
    assert [r["name"] for r in result.rows] == ["FAKEA", "FAKEB", "FAKEC"]
    assert [r["invested"] for r in result.rows] == ["1000.00", "10000.00", "8641.50"]
    assert [r["current"] for r in result.rows] == ["1150.00", "9000.00", "9101.75"]
    assert sum(D(r["invested"]) for r in result.rows) == D("19641.50")
    assert sum(D(r["current"]) for r in result.rows) == D("19251.75")
    assert {r["asset_type"] for r in result.rows} == {"stock"}


def test_zero_buy_price_is_accepted_with_zero_invested():
    result = parse_bytes("z.csv", (FIXTURES / "stock_zero_invested.csv").read_bytes())
    assert result.error_count == 0
    fakez = result.rows[1]
    assert (fakez["name"], fakez["invested"], fakez["current"]) == ("FAKEZ", "0.00", "250.00")


def test_current_value_column_is_used_as_given():
    result = parse_csv_text("Symbol,Quantity,Buy Price,Current Value\nFAKEA,10,100.00,1150.00\n")
    assert result.error_count == 0
    assert (result.rows[0]["invested"], result.rows[0]["current"]) == ("1000.00", "1150.00")


def test_missing_price_and_value_column_is_an_error():
    result = parse_csv_text("Symbol,Quantity,Buy Price\nFAKEA,10,100.00\n")
    assert result.rows == []
    assert any(e.column == "Current Price" for e in result.errors)


def test_missing_required_column():
    result = parse_csv_text("Symbol,Buy Price,Current Price\nA,1.00,2.00\n")
    assert result.rows == [] and any(e.column == "Quantity" for e in result.errors)


def test_bad_rows_reported_with_row_numbers():
    result = parse_csv_text(
        "Symbol,Quantity,Buy Price,Current Price\n"
        "OK,1,10.00,11.00\n"
        ",1,10.00,11.00\n"
        "Q,x,10.00,11.00\n"
        "B,1,-1,11.00\n"
        "P,1,10.00,\n"
        "Frac,1.5,10.00,12.00\n"
    )
    assert [r["name"] for r in result.rows] == ["OK", "Frac"]
    assert {(e.row, e.column) for e in result.errors} == {
        (2, "Symbol"),
        (3, "Quantity"),
        (4, "Buy Price"),
        (5, "Current Price"),
    }
    assert result.rows[1]["invested"] == "15.00" and result.rows[1]["current"] == "18.00"


def test_template_is_header_only():
    assert template_csv() == "Symbol,Quantity,Buy Price,Current Price\r\n"
    assert parse_csv_text(template_csv()).data_rows == 0
