"""T-042, T-046: SIP parser against tests/fixtures/README.md hand-calculated totals.

sip_holdings: invested 10,000 + 10,000 + 20,000 = 40,000.00; current 11,500 + 9,000 + 22,000
= 42,500.00. Units 100.000, 250.500, 80.250.
"""

import io
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from apps.imports.parser_sip import HEADERS, parse_sip, template_csv
from apps.imports.safety import UploadRejected, check_upload

FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"
D = Decimal


def parse_bytes(name: str, data: bytes):
    return parse_sip(check_upload(SimpleUploadedFile(name, data)))


def parse_csv_text(text: str):
    return parse_bytes("s.csv", text.encode())


@pytest.mark.parametrize("name", ["sip_holdings.csv", "sip_holdings.xlsx"])
def test_fixture_totals_match_readme(name):
    result = parse_bytes(name, (FIXTURES / name).read_bytes())
    assert result.error_count == 0
    assert [r["name"] for r in result.rows] == [
        "Fictional Growth Fund A",
        "Fictional Value Fund B",
        "Fictional Index Fund C",
    ]
    assert [r["units"] for r in result.rows] == ["100.0000", "250.5000", "80.2500"]
    assert sum(D(r["invested"]) for r in result.rows) == D("40000.00")
    assert sum(D(r["current"]) for r in result.rows) == D("42500.00")
    assert {r["asset_type"] for r in result.rows} == {"mutual_fund"}
    assert result.data_rows == 3


def test_alias_headers_and_rupee_formats():
    result = parse_csv_text(
        "Scheme Name,Units Held,Amount Invested,Market Value\n"
        'Fund X,"1,000.5","Rs. 1,000.00",₹1200\n'
    )
    assert result.error_count == 0
    assert result.rows[0]["units"] == "1000.5000"
    assert result.rows[0]["invested"] == "1000.00"
    assert result.rows[0]["current"] == "1200.00"


def test_bad_rows_reported_with_row_numbers_and_good_rows_kept():
    result = parse_csv_text(
        "Fund Name,Units,Invested Amount,Current Value\n"
        "Good,10,100.00,110.00\n"
        ",10,100.00,110.00\n"
        "Bad units,abc,100.00,110.00\n"
        "Neg,10,-5,110.00\n"
        "Empty current,10,100.00,\n"
        "Zero units,0,100.00,110.00\n"
        "Good2,5,50.00,40.00\n"
    )
    assert [r["name"] for r in result.rows] == ["Good", "Good2"]
    by_row = {(e.row, e.column) for e in result.errors}
    assert by_row == {
        (2, "Fund Name"),
        (3, "Units"),
        (4, "Invested Amount"),
        (5, "Current Value"),
        (6, "Units"),
    }
    assert all("abc" not in e.reason for e in result.errors)  # values are never echoed


def test_missing_required_column_reports_and_returns_no_rows():
    result = parse_csv_text("Fund Name,Units,Invested Amount\nA,1,1.00\n")
    assert result.rows == []
    assert any(e.column == "Current Value" and e.row is None for e in result.errors)


def test_unknown_column_is_ignored_with_a_note():
    result = parse_csv_text(
        "Fund Name,Units,Invested Amount,Current Value,Folio\nA,1,1.00,2.00,9\n"
    )
    assert len(result.rows) == 1
    assert any(e.column == "Folio" for e in result.errors)


def test_blank_rows_skipped_and_header_only_gives_no_rows():
    assert parse_csv_text("Fund Name,Units,Invested Amount,Current Value\n,,,\n").data_rows == 0


def test_xlsx_formula_cells_are_not_evaluated():
    wb = Workbook()
    wb.active.append(HEADERS)
    wb.active.append(["F", 1, 100, "=1+1"])
    buf = io.BytesIO()
    wb.save(buf)
    result = parse_bytes("f.xlsx", buf.getvalue())
    assert result.rows == []  # no cached value: treated as empty, not computed
    assert result.errors[0].column == "Current Value"


def test_unsafe_files_rejected_by_shared_checks():
    with pytest.raises(UploadRejected):
        parse_bytes("x.csv", (FIXTURES / "png_disguised_as_statement.csv").read_bytes())


def test_template_is_header_only():
    assert template_csv() == "Fund Name,Units,Invested Amount,Current Value\r\n"
    assert parse_csv_text(template_csv()).data_rows == 0
