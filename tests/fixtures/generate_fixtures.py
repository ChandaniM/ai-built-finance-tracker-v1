"""Generate fictional test fixtures (T-010). All data is made up.

Usage (from repo root):
    .venv/bin/python tests/fixtures/generate_fixtures.py            # small committed files
    .venv/bin/python tests/fixtures/generate_fixtures.py --large    # oversized files into tests/fixtures/generated/ (gitignored)

XLSX is written with the standard library only (zipfile) so no extra dependency is needed.
Expected totals are asserted here AND hand-calculated in README.md.
"""

import argparse
import csv
import zipfile
from decimal import Decimal as D
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent

BANK_HEADER = ["Date", "Description", "Debit", "Credit", "Balance"]
# (date dd/mm/yyyy, description, debit, credit). Opening balance 50,000.00.
BANK_ROWS = [
    ("01/10/2026", "SALARY FAKECORP PVT LTD", "", "85000.00"),
    ("02/10/2026", "RENT TO MR TESTLANDLORD", "25000.00", ""),
    ("03/10/2026", "GROCERY MADEUP MART", "3200.50", ""),
    ("05/10/2026", "ELECTRICITY BILL FAKEPOWER", "1450.75", ""),
    ("07/10/2026", "TRANSFER TO OWN SAVINGS XXXXXX1234", "10000.00", ""),
    ("10/10/2026", "SIP FAKEFUND AUTO DEBIT", "5000.00", ""),
    ("12/10/2026", "RESTAURANT PRETEND BISTRO", "1299.00", ""),
    ("15/10/2026", "CAB RIDE FAKECABS", "450.25", ""),
    ("20/10/2026", "SAVINGS INTEREST", "", "120.00"),
    ("25/10/2026", "REFUND MADEUP SHOP", "", "500.00"),
]
OPENING = D("50000.00")

SIP_HEADER = ["Fund Name", "Units", "Invested Amount", "Current Value"]
SIP_ROWS = [
    ("Fictional Growth Fund A", "100.000", "10000.00", "11500.00"),
    ("Fictional Value Fund B", "250.500", "10000.00", "9000.00"),
    ("Fictional Index Fund C", "80.250", "20000.00", "22000.00"),
]

STOCK_HEADER = ["Symbol", "Quantity", "Buy Price", "Current Price"]
STOCK_ROWS = [
    ("FAKEA", "10", "100.00", "115.00"),
    ("FAKEB", "50", "200.00", "180.00"),
    ("FAKEC", "7", "1234.50", "1300.25"),
]
STOCK_ZERO_ROWS = [("FAKEA", "10", "100.00", "115.00"), ("FAKEZ", "5", "0.00", "50.00")]


def bank_with_balance():
    bal, out = OPENING, []
    for d, desc, deb, cred in BANK_ROWS:
        bal += D(cred or "0") - D(deb or "0")
        out.append([d, desc, deb, cred, f"{bal:.2f}"])
    return out


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def col(n):
    return chr(ord("A") + n)


def write_xlsx(path, header, rows, numeric_cols=()):
    """Minimal valid single-sheet XLSX, standard library only."""

    def cell(r, c, v):
        ref = f"{col(c)}{r}"
        if c in numeric_cols and v != "":
            return f'<c r="{ref}"><v>{v}</v></c>'
        if v == "":
            return ""
        return f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>'

    all_rows = [header] + [list(r) for r in rows]
    sheet_rows = "".join(
        f'<row r="{i}">' + "".join(cell(i, c, v) for c, v in enumerate(r)) + "</row>"
        for i, r in enumerate(all_rows, start=1)
    )
    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{sheet_rows}</sheetData></worksheet>"
    )
    parts = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": sheet,
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)


def check_expected():
    credits = sum(D(r[3] or "0") for r in BANK_ROWS)
    debits = sum(D(r[2] or "0") for r in BANK_ROWS)
    assert credits == D("85620.00"), credits
    assert debits == D("46400.50"), debits
    spending = debits - D("10000.00") - D("5000.00")  # minus transfer and SIP purchase
    assert spending == D("31400.50"), spending
    assert credits - spending == D("54219.50")
    assert OPENING + credits - debits == D("89219.50")
    for rows, qi, pi, ci in ((SIP_ROWS, None, 2, 3),):
        inv = sum(D(r[pi]) for r in rows)
        cur = sum(D(r[ci]) for r in rows)
        assert (inv, cur) == (D("40000.00"), D("42500.00"))
    inv = sum(D(r[0 + 1]) * D(r[2]) for r in STOCK_ROWS)
    cur = sum(D(r[1]) * D(r[3]) for r in STOCK_ROWS)
    assert (inv, cur) == (D("19641.50"), D("19251.75")), (inv, cur)


def small():
    check_expected()
    write_csv(HERE / "bank_statement.csv", BANK_HEADER, bank_with_balance())
    write_xlsx(
        HERE / "bank_statement.xlsx", BANK_HEADER, bank_with_balance(), numeric_cols=(2, 3, 4)
    )
    write_csv(HERE / "sip_holdings.csv", SIP_HEADER, SIP_ROWS)
    write_xlsx(HERE / "sip_holdings.xlsx", SIP_HEADER, SIP_ROWS, numeric_cols=(1, 2, 3))
    write_csv(HERE / "stock_holdings.csv", STOCK_HEADER, STOCK_ROWS)
    write_xlsx(HERE / "stock_holdings.xlsx", STOCK_HEADER, STOCK_ROWS, numeric_cols=(1, 2, 3))
    write_csv(HERE / "stock_zero_invested.csv", STOCK_HEADER, STOCK_ZERO_ROWS)
    # bad rows: 3 good, 3 bad (row numbers are data rows, header excluded)
    write_csv(
        HERE / "bank_bad_rows.csv",
        BANK_HEADER,
        [
            ["01/10/2026", "GOOD ROW ONE", "100.00", "", "900.00"],
            ["31/02/2026", "BAD DATE (no 31 Feb)", "50.00", "", "850.00"],
            ["03/10/2026", "GOOD ROW TWO", "", "200.00", "1050.00"],
            ["04/10/2026", "BAD AMOUNT", "abc", "", "1050.00"],
            ["05/10/2026", "GOOD ROW THREE", "25.00", "", "1025.00"],
            ["06/10/2026", "BAD BOTH DEBIT AND CREDIT EMPTY", "", "", "1025.00"],
        ],
    )
    # unknown columns
    write_csv(
        HERE / "bank_unknown_columns.csv",
        ["Foo", "Bar", "Baz", "Qux"],
        [["a", "b", "c", "d"], ["e", "f", "g", "h"]],
    )
    # wrong type: harmless fake files
    (HERE / "wrong_type_fake.exe").write_bytes(
        b"MZ" + b"FAKE NOT A REAL EXECUTABLE. Test fixture only.\n" * 3
    )
    # PNG magic bytes but .csv extension (content/extension mismatch)
    (HERE / "png_disguised_as_statement.csv").write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
    (HERE / "notes.txt").write_text("Plain text file, not a statement.\n")
    (HERE / "empty.csv").write_bytes(b"")
    (HERE / "header_only.csv").write_text(",".join(BANK_HEADER) + "\n")


def large():
    out = HERE / "generated"
    out.mkdir(exist_ok=True)
    limit = 10 * 1024 * 1024
    # oversized by bytes: valid CSV, 10 MB + 1 byte
    p = out / "oversized_10mb_plus_1.csv"
    line = "01/10/2026,PADDING ROW,1.00,,1.00\n"
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(",".join(BANK_HEADER) + "\n")
        size = f.tell()
        while size + len(line) <= limit:
            f.write(line)
            size += len(line)
    with open(p, "ab") as f:
        f.write(b"x" * (limit + 1 - p.stat().st_size))
    assert p.stat().st_size == limit + 1
    # exactly 20,000 rows (allowed) and 20,001 rows (over the row cap)
    for n in (20000, 20001):
        write_csv(
            out / f"rows_{n}.csv",
            BANK_HEADER,
            [["01/10/2026", f"ROW {i}", "1.00", "", "1.00"] for i in range(n)],
        )
    # 1,000 rows for the performance target (FR-7: under 10 s)
    write_csv(
        out / "rows_1000.csv",
        BANK_HEADER,
        [["01/10/2026", f"ROW {i}", "1.00", "", "1.00"] for i in range(1000)],
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--large", action="store_true")
    a = ap.parse_args()
    large() if a.large else small()
    print("done")
