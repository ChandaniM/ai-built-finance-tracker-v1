"""T-010 fix: the XLSX fixtures open in openpyxl and match their CSV twins and README totals."""

import csv
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import load_workbook

FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"


def xlsx_rows(name):
    wb = load_workbook(FIXTURES / name, read_only=True, data_only=True)
    try:
        return [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
    finally:
        wb.close()


def csv_rows(name):
    with open(FIXTURES / name, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


@pytest.mark.parametrize("stem", ["bank_statement", "sip_holdings", "stock_holdings"])
def test_headers_are_text_and_match_csv(stem):
    x, c = xlsx_rows(f"{stem}.xlsx"), csv_rows(f"{stem}.csv")
    assert x[0] == c[0]
    assert all(isinstance(h, str) for h in x[0])
    assert len(x) == len(c)


def test_bank_xlsx_totals_match_readme():
    rows = xlsx_rows("bank_statement.xlsx")[1:]
    debits = sum(Decimal(str(r[2])) for r in rows if r[2] is not None)
    credits = sum(Decimal(str(r[3])) for r in rows if r[3] is not None)
    assert (debits, credits) == (Decimal("46400.5"), Decimal("85620"))


def test_sip_xlsx_totals_match_readme():
    rows = xlsx_rows("sip_holdings.xlsx")[1:]
    assert sum(Decimal(str(r[2])) for r in rows) == Decimal("40000")
    assert sum(Decimal(str(r[3])) for r in rows) == Decimal("42500")


def test_stock_xlsx_totals_match_readme():
    rows = xlsx_rows("stock_holdings.xlsx")[1:]
    invested = sum(Decimal(str(r[1])) * Decimal(str(r[2])) for r in rows)
    current = sum(Decimal(str(r[1])) * Decimal(str(r[3])) for r in rows)
    assert (invested, current) == (Decimal("19641.50"), Decimal("19251.75"))
