"""T-033: generic CSV/XLSX parser, row and column errors, formulas, 1,000-row timing."""

import io
import time
from decimal import Decimal
from pathlib import Path

import openpyxl.xml
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from apps.imports.parser import parse_statement
from apps.imports.safety import UploadRejected, check_upload

FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"
GENERATED = FIXTURES / "generated"


def parse_file(name: str, directory: Path = FIXTURES):
    path = directory / name
    return parse_statement(check_upload(SimpleUploadedFile(path.name, path.read_bytes())))


def parse_xlsx_rows(rows):
    wb = Workbook()
    for r in rows:
        wb.active.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return parse_statement(check_upload(SimpleUploadedFile("s.xlsx", buf.getvalue())))


def totals(result):
    out = sum(Decimal(r["amount"]) for r in result.rows if r["direction"] == "out")
    inn = sum(Decimal(r["amount"]) for r in result.rows if r["direction"] == "in")
    return out, inn


@pytest.mark.parametrize("name", ["bank_statement.csv", "bank_statement.xlsx"])
def test_bank_fixture_matches_readme_totals(name):
    result = parse_file(name)
    assert result.error_count == 0
    assert len(result.rows) == 10
    assert sum(r["direction"] == "out" for r in result.rows) == 7
    assert totals(result) == (Decimal("46400.50"), Decimal("85620.00"))
    assert result.rows[0]["date"] == "2026-10-01"
    assert result.rows[0]["direction"] == "in"


def test_csv_and_xlsx_give_identical_rows():
    assert parse_file("bank_statement.csv").rows == parse_file("bank_statement.xlsx").rows


def test_bad_rows_file_reports_row_numbers_and_columns():
    result = parse_file("bank_bad_rows.csv")
    assert [r["row"] for r in result.rows] == [1, 3, 5]
    assert [(e.row, e.column) for e in result.errors] == [
        (2, "Date"),
        (4, "Debit"),
        (6, "Debit/Credit"),
    ]
    assert result.error_count == 3
    assert totals(result) == (Decimal("125.00"), Decimal("200.00"))


def test_error_messages_do_not_echo_cell_values():
    text = " ".join(e.reason for e in parse_file("bank_bad_rows.csv").errors)
    assert "abc" not in text and "31/02" not in text


def test_unknown_columns_flagged_and_nothing_guessed():
    result = parse_file("bank_unknown_columns.csv")
    assert result.rows == []
    cols = {(e.row, e.column) for e in result.errors}
    assert {(None, "Foo"), (None, "Bar"), (None, "Baz"), (None, "Qux")} <= cols
    assert {(None, "Date"), (None, "Description"), (None, "Debit"), (None, "Credit")} <= cols


def test_header_only_gives_no_rows_and_no_errors():
    result = parse_file("header_only.csv")
    assert result.rows == [] and result.error_count == 0


def test_extra_known_column_balance_is_ignored_silently():
    assert parse_file("bank_statement.csv").column_mapping["date"] == "Date"
    assert not [e for e in parse_file("bank_statement.csv").errors]


def test_indian_grouping_and_rupee_signs_and_other_date_format():
    csv_text = (
        "Txn Date,Narration,Withdrawal,Deposit\n"
        '2026-10-05,Rent,"₹1,25,000.50",\n'
        "06-10-2026,Pay,,Rs. 2500\n"
    )
    result = parse_statement(check_upload(SimpleUploadedFile("a.csv", csv_text.encode())))
    assert result.error_count == 0
    assert totals(result) == (Decimal("125000.50"), Decimal("2500.00"))


@pytest.mark.parametrize(
    ("debit", "credit", "column"),
    [("-5", "", "Debit"), ("0", "", "Debit"), ("1.234", "", "Debit"), ("5", "5", "Debit/Credit")],
)
def test_bad_amount_cases(debit, credit, column):
    text = f"Date,Description,Debit,Credit\n01/10/2026,x,{debit},{credit}\n"
    result = parse_statement(check_upload(SimpleUploadedFile("a.csv", text.encode())))
    assert result.rows == []
    assert result.errors[0].column == column


def test_formulas_are_never_evaluated():
    result = parse_xlsx_rows(
        [
            ["Date", "Description", "Debit", "Credit"],
            ["01/10/2026", '=HYPERLINK("http://evil.example","click")', "=1+1", None],
            ["02/10/2026", "=2+2", 10, None],
        ]
    )
    # Formula cells have no cached value (openpyxl wrote none): they read as empty, not as 2 or 4.
    assert [r["amount"] for r in result.rows] == ["10.00"]
    assert result.rows[0]["description"] == ""
    assert result.errors[0].row == 1  # first row: Debit empty and Credit empty
    assert "2" not in {r["amount"] for r in result.rows}


def test_csv_formula_text_stays_plain_text():
    text = "Date,Description,Debit,Credit\n01/10/2026,=cmd|' /C calc'!A0,5,\n"
    result = parse_statement(check_upload(SimpleUploadedFile("a.csv", text.encode())))
    assert result.rows[0]["description"].startswith("=cmd")  # stored as text, never executed


def test_defusedxml_is_active_for_openpyxl():
    assert openpyxl.xml.DEFUSEDXML is True


def test_xml_entity_bomb_inside_xlsx_is_refused():
    import zipfile

    bomb = (
        '<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetData><row r='1'><c r='A1' t='inlineStr'><is><t>&b;</t></is></c></row></sheetData>"
        "</worksheet>"
    )
    src = (FIXTURES / "bank_statement.xlsx").read_bytes()
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(src)) as zin, zipfile.ZipFile(out, "w") as zout:
        for item in zin.infolist():
            data = bomb.encode() if item.filename == "xl/worksheets/sheet1.xml" else zin.read(item)
            zout.writestr(item.filename, data)
    with pytest.raises(UploadRejected):
        parse_statement(check_upload(SimpleUploadedFile("a.xlsx", out.getvalue())))


# ---- caps and performance (generated fixtures: run `generate_fixtures.py --large` first) ----


def test_rows_20000_accepted_and_20001_rejected():
    ok = parse_file("rows_20000.csv", GENERATED)
    assert len(ok.rows) == 20000
    with pytest.raises(UploadRejected, match="more than 20,000 rows"):
        parse_file("rows_20001.csv", GENERATED)


def test_xlsx_row_cap(settings):
    settings.IMPORTS = {**settings.IMPORTS, "MAX_ROWS": 5}
    rows = [["Date", "Description", "Debit", "Credit"]] + [["01/10/2026", "x", 1, None]] * 6
    with pytest.raises(UploadRejected, match="more than 5 rows"):
        parse_xlsx_rows(rows)


def test_1000_rows_parse_under_10_seconds_csv_and_xlsx():
    start = time.perf_counter()
    result = parse_file("rows_1000.csv", GENERATED)
    csv_seconds = time.perf_counter() - start
    assert len(result.rows) == 1000 and result.error_count == 0
    rows = [["Date", "Description", "Debit", "Credit"]] + [
        ["01/10/2026", f"ROW {i}", 1, None] for i in range(1000)
    ]
    start = time.perf_counter()
    xres = parse_xlsx_rows(rows)
    xlsx_seconds = time.perf_counter() - start
    assert len(xres.rows) == 1000
    print(f"PERF 1000 rows: csv {csv_seconds:.3f}s, xlsx {xlsx_seconds:.3f}s")  # noqa: T201
    assert csv_seconds < 10 and xlsx_seconds < 10
