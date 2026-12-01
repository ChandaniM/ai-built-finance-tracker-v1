"""Tester 2 independent probes for T-010, T-032, T-033, T-034 (run in the test container).
Run: docker compose run --rm test sh -c "python -m pytest -p no:cacheprovider -s -q /work/docs/qa/sprint3-screens/B/qa_probe_B.py --rootdir=/work -c /work/pyproject.toml"
"""

import csv
import io
import logging
import time
import zipfile
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

import openpyxl
import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.imports.models import ImportBatch
from apps.imports.parser import parse_statement
from apps.imports.safety import UploadRejected, check_upload
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

User = get_user_model()
F = Path("/work/tests/fixtures")
PW = "correct horse battery staple"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def mk(email):
    u = User.objects.create_user(email, PW)
    record_consent(u)
    c = Client()
    c.force_login(u)
    return c, u


def post(c, name, data):
    return c.post(reverse("imports:index"), {"statement": SimpleUploadedFile(name, data)})


def files(media):
    d = media / "imports"
    return list(d.iterdir()) if d.exists() else []


def xlsx_bytes(rows, formulas=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    for addr, f in (formulas or {}).items():
        ws[addr] = f
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def zip_with(extra: dict, base: bytes | None = None, compress=zipfile.ZIP_DEFLATED):
    base = base or xlsx_bytes([["Date", "Description", "Debit", "Credit"], ["01/10/2026", "x", 1, None]])
    src = zipfile.ZipFile(io.BytesIO(base))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compress) as z:
        for i in src.infolist():
            z.writestr(i.filename, src.read(i.filename))
        for k, v in extra.items():
            z.writestr(k, v)
    return out.getvalue()


# ---------------- T-010 ----------------
@pytest.mark.django_db
def test_t010_xlsx_and_totals():
    def rd(n):
        wb = openpyxl.load_workbook(F / n, read_only=True, data_only=True)
        return [list(r) for r in wb.active.iter_rows(values_only=True)]

    for n in ("bank_statement", "sip_holdings", "stock_holdings"):
        x = rd(n + ".xlsx")
        c = list(csv.reader(open(F / (n + ".csv"))))
        assert len(x) == len(c)
        for a, b in zip(x, c):
            for p, q in zip(a, b):
                assert (p in (None, "") and q == "") or str(p) == q or D(str(p)) == D(q), (n, p, q)
        print("T010", n, "rows", len(x), "types", [type(v).__name__ for v in x[1]])
    r = rd("bank_statement.xlsx")[1:]
    deb = sum(D(str(x[2])) for x in r if x[2] not in (None, ""))
    cr = sum(D(str(x[3])) for x in r if x[3] not in (None, ""))
    sp = deb - D(10000) - D(5000)
    print("T010 bank debits", deb, "credits", cr, "spending", sp, "net", cr - sp, "closing", D(50000) + cr - deb, "last bal", r[-1][4])
    assert (deb, cr, sp, cr - sp) == (D("46400.50"), D("85620.00"), D("31400.50"), D("54219.50"))
    # running balance chain
    bal = D(50000)
    for x in r:
        bal += D(str(x[3] or 0)) - D(str(x[2] or 0))
        assert bal == D(str(x[4])), x
    s = rd("sip_holdings.xlsx")[1:]
    inv = sum(D(str(x[2])) for x in s)
    cur = sum(D(str(x[3])) for x in s)
    print("T010 sip", inv, cur, cur - inv, (cur - inv) / inv * 100, [(D(str(x[3])) - D(str(x[2]))) / D(str(x[2])) * 100 for x in s])
    assert (inv, cur) == (D(40000), D(42500))
    k = rd("stock_holdings.xlsx")[1:]
    inv = sum(D(str(x[1])) * D(str(x[2])) for x in k)
    cur = sum(D(str(x[1])) * D(str(x[3])) for x in k)
    print("T010 stock", inv, cur, cur - inv, (cur - inv) / inv * 100, [(D(str(x[1])) * (D(str(x[3])) - D(str(x[2]))), (D(str(x[3])) / D(str(x[2])) - 1) * 100) for x in k])
    assert (inv, cur) == (D("19641.50"), D("19251.75"))
    for n in ("bank_statement.xlsx", "sip_holdings.xlsx", "stock_holdings.xlsx"):
        z = zipfile.ZipFile(F / n)
        assert z.testzip() is None
        print("T010 zip", n, [i.filename for i in z.infolist()][:4], "creator", openpyxl.load_workbook(F / n).properties.creator)
    gen = sorted((F / "generated").iterdir())
    for g in gen:
        print("T010 generated", g.name, g.stat().st_size, sum(1 for _ in open(g, "rb")))


# ---------------- T-032 ----------------
@pytest.mark.django_db
@pytest.mark.parametrize(
    "name,data",
    [
        ("oversized_10mb_plus_1.csv", None),
        ("rows_20001.csv", None),
        ("wrong_type_fake.exe", None),
        ("png_disguised_as_statement.csv", None),
        ("notes.txt", None),
        ("empty.csv", None),
    ],
)
def test_t032_reject_fixture(media, name, data):
    c, u = mk(f"{name[:5]}@example.com")
    p = F / name if (F / name).exists() else F / "generated" / name
    r = post(c, name, p.read_bytes())
    print("T032", name, r.status_code, r.content.decode().split('id="reject"')[-1][:230].replace("\n", " ") if b'id="reject"' in r.content else "NO REJECT BOX")
    assert r.status_code == 400 and files(media) == [] and ImportBatch.objects.unscoped().count() == 0
    assert name.encode() not in r.content


@pytest.mark.django_db
def test_t032_boundaries(media):
    c, u = mk("b@example.com")
    p = F / "generated" / "rows_20000.csv"
    r = post(c, "rows_20000.csv", p.read_bytes())
    print("T032 rows_20000 ->", r.status_code, ImportBatch.objects.for_user(u).count())
    assert r.status_code == 302
    # exactly 10 MB valid csv accepted by size check
    head = b"Date,Description,Debit,Credit\n"
    line = b"01/10/2026,abc,1.00,\n"
    body = head + line * ((10 * 1024 * 1024 - len(head)) // len(line))
    body += b"#" * (10 * 1024 * 1024 - len(body))
    assert len(body) == 10 * 1024 * 1024
    class U:  # exact size check function level
        name = "x.csv"; size = len(body)
        def __init__(s): s.f = io.BytesIO(body)
        def seek(s, *a): return s.f.seek(*a)
        def read(s, *a): return s.f.read(*a)
    try:
        check_upload(U())
        print("T032 exactly 10MB passes check_upload")
    except UploadRejected as e:
        print("T032 exactly 10MB rejected:", e)
    # lying about size: declared small, actual big
    big = body + b"x" * 5
    class L(U):
        size = 100
        def __init__(s): s.f = io.BytesIO(big)
    with pytest.raises(UploadRejected):
        check_upload(L())
    print("T032 declared-size lie rejected")


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["a.EXE", "a.xlsm", "a.xls", "a.xlsb", "a", "a.csv.exe", "a.pdf", "a.csv "])
def test_t032_ext(media, name):
    c, u = mk("e@example.com")
    r = post(c, name, b"Date,Description,Debit,Credit\n01/10/2026,x,1.00,\n")
    print("T032 ext", repr(name), r.status_code)
    assert r.status_code == 400 and files(media) == []


@pytest.mark.django_db
def test_t032_xlsx_attacks(media):
    c, u = mk("x@example.com")
    cases = {
        "macro_vba.xlsx": zip_with({"xl/vbaProject.bin": b"\x00\x01"}),
        "macro_ct.xlsx": zip_with({}, base=zip_with({}).replace(b"spreadsheetml.sheet.main+xml", b"ms-excel.sheet.macroEnabled.main+xml") if False else None),
        "extlink.xlsx": zip_with({"xl/externalLinks/externalLink1.xml": "<externalLink/>"}),
        "xlsm_named_xlsx.xlsx": zip_with({"xl/macrosheets/sheet1.xml": "<x/>"}),
        "notxlsx.xlsx": zip_with({}, base=None) and zip_with({}).replace(b"xl/workbook.xml", b"xl/wrkbook.xml"),
        "garbage.xlsx": b"PK\x03\x04" + b"junk" * 100,
        "csv_named_xlsx.xlsx": b"Date,Description,Debit,Credit\n01/10/2026,x,1.00,\n",
        "xlsx_named_csv.csv": xlsx_bytes([["Date", "Description", "Debit", "Credit"]]),
    }
    # content-type macro marker
    base = xlsx_bytes([["Date", "Description", "Debit", "Credit"], ["01/10/2026", "x", 1, None]])
    zin = zipfile.ZipFile(io.BytesIO(base)); out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i in zin.infolist():
            d = zin.read(i.filename)
            if i.filename == "[Content_Types].xml":
                d = d.replace(b"spreadsheetml.sheet.main+xml", b"ms-excel.sheet.macroEnabled.main+xml")
            z.writestr(i.filename, d)
    cases["macro_ct.xlsx"] = out.getvalue()
    # zip bombs
    cases["bomb_entry.xlsx"] = zip_with({"xl/media/bomb.bin": b"\x00" * (60 * 1024 * 1024)})
    cases["bomb_many.xlsx"] = zip_with({f"xl/media/f{i}.txt": b"a" for i in range(300)})
    for n, d in cases.items():
        r = post(c, n, d)
        msg = r.content.decode().split('id="reject"')[-1][:200].replace("\n", " ") if b'id="reject"' in r.content else "NO REJECT BOX"
        print("T032", n, len(d), r.status_code, msg)
        assert r.status_code == 400, n
        assert files(media) == [] and ImportBatch.objects.unscoped().count() == 0, n
    # many mid-size entries, each <1MB (under per-entry rule) but total >50MB: ratio per entry small enough?
    d = zip_with({f"xl/media/m{i}.bin": b"\x00" * (900_000) for i in range(70)})
    try:
        check_upload(SimpleUploadedFile("t.xlsx", d))
        print("T032 GAP: total-expansion bomb of 63MB in 70 entries (size", len(d), ") ACCEPTED by check_upload")
    except UploadRejected as e:
        print("T032 total-expansion bomb rejected:", e)


# ---------------- T-033 ----------------
@pytest.mark.django_db
def test_t033_bad_rows_and_unknown():
    from apps.imports.safety import CheckedUpload

    res = parse_statement(CheckedUpload("csv", (F / "bank_bad_rows.csv").read_bytes()))
    print("T033 bad_rows rows_ok", [r["row"] for r in res.rows], "errors", [(e.row, e.column, e.reason) for e in res.errors])
    print((F / "bank_bad_rows.csv").read_text())
    res = parse_statement(CheckedUpload("csv", (F / "bank_unknown_columns.csv").read_bytes()))
    print("T033 unknown", res.rows, [(e.row, e.column, e.reason) for e in res.errors])
    for n in ("header_only.csv",):
        res = parse_statement(CheckedUpload("csv", (F / n).read_bytes()))
        print("T033", n, res.rows, [(e.row, e.column, e.reason) for e in res.errors])
    # extra unknown col with good ones
    d = b"Date,Description,Debit,Credit,Foo\n01/10/2026,x,1.00,,zz\n"
    res = parse_statement(CheckedUpload("csv", d))
    print("T033 extra col", len(res.rows), [(e.row, e.column, e.reason) for e in res.errors])
    # edge amounts
    d = b"Date,Description,Debit,Credit\n01/10/2026,a,-5,\n01/10/2026,b,1e5,\n01/10/2026,c,\"1,234.50\",\n01/10/2026,d,0,\n01/10/2026,e,1.234,\n01/10/2026,f,99999999999999,\n01/10/2026,g,nan,\n01/10/2026,h,inf,\n29/02/2026,i,1,\n29/02/2028,j,1,\n01/10/2026,k,5,5\n"
    res = parse_statement(CheckedUpload("csv", d))
    print("T033 edge ok", [(r["row"], r["amount"]) for r in res.rows])
    print("T033 edge err", [(e.row, e.column, e.reason) for e in res.errors])


@pytest.mark.django_db
def test_t033_perf_and_formulas(media):
    c, u = mk("p@example.com")
    lines = ["Date,Description,Debit,Credit"] + [f"{(i % 28) + 1:02d}/10/2026,Shop {i},{i + 1}.25," for i in range(1000)]
    t = time.perf_counter(); r = post(c, "p.csv", "\n".join(lines).encode()); dt = time.perf_counter() - t
    print("T033 PERF 1000 csv full request", round(dt, 3), r.status_code, ImportBatch.objects.for_user(u).first().row_count)
    rows = [["Date", "Description", "Debit", "Credit"]] + [[f"{(i % 28) + 1:02d}/10/2026", f"Shop {i}", i + 1.25, None] for i in range(1000)]
    t = time.perf_counter(); r = post(c, "p.xlsx", xlsx_bytes(rows)); dt = time.perf_counter() - t
    print("T033 PERF 1000 xlsx full request", round(dt, 3), r.status_code)
    # 20000-row xlsx timing
    rows = [["Date", "Description", "Debit", "Credit"]] + [[f"{(i % 28) + 1:02d}/10/2026", f"Shop {i}", i + 1.25, None] for i in range(20000)]
    big = xlsx_bytes(rows)
    t = time.perf_counter(); r = post(c, "p2.xlsx", big); dt = time.perf_counter() - t
    print("T033 PERF 20000 xlsx full request", round(dt, 3), r.status_code, len(big))

    # formulas
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["Date", "Description", "Debit", "Credit"])
    ws.append(["01/10/2026", "=HYPERLINK(\"http://evil\",\"x\")", "=1+1", None])
    ws.append(["02/10/2026", "=cmd|' /C calc'!A0", 5, None])
    ws.append(["03/10/2026", "ok", "=SUM(1,2)", None])
    b = io.BytesIO(); wb.save(b)
    from apps.imports.safety import CheckedUpload

    res = parse_statement(CheckedUpload("xlsx", b.getvalue()))
    print("T033 formula rows", res.rows, [(e.row, e.column, e.reason) for e in res.errors])
    assert not any(r["amount"] == "2.00" for r in res.rows)
    from openpyxl.xml import DEFUSEDXML
    print("T033 DEFUSEDXML", DEFUSEDXML)
    # XXE
    base = xlsx_bytes([["Date", "Description", "Debit", "Credit"], ["01/10/2026", "x", 1, None]])
    zin = zipfile.ZipFile(io.BytesIO(base)); out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i in zin.infolist():
            d = zin.read(i.filename)
            if i.filename.startswith("xl/worksheets/sheet1"):
                d = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]>' + d.split(b"?>", 1)[-1].replace(b"<sheetData>", b"<sheetData>")
            z.writestr(i.filename, d)
    r = post(c, "xxe.xlsx", out.getvalue())
    print("T033 XXE", r.status_code, r.content.decode().split('id="reject"')[-1][:160].replace("\n", " "))
    assert r.status_code == 400 and b"root:" not in r.content
    # billion laughs
    bl = b'<?xml version="1.0"?><!DOCTYPE l [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]>'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i in zin.infolist():
            d = zin.read(i.filename)
            if i.filename.startswith("xl/sharedStrings") or i.filename.startswith("xl/worksheets/sheet1"):
                d = bl + d.split(b"?>", 1)[-1]
            z.writestr(i.filename, d)
    r = post(c, "bl.xlsx", out.getvalue())
    print("T033 entity decl", r.status_code)
    assert r.status_code == 400


# ---------------- T-034 ----------------
@pytest.mark.django_db
def test_t034_flow(media, caplog):
    caplog.set_level(logging.DEBUG)
    c, u = mk("a@example.com")
    c2, u2 = mk("b@example.com")
    tx0 = Transaction.objects.unscoped().count()
    post(c, "bank_bad_rows.csv", (F / "bank_bad_rows.csv").read_bytes())
    b = ImportBatch.objects.for_user(u).get()
    assert len(files(media)) == 1
    # isolation
    for act in ("confirm", "cancel"):
        r = c2.post(reverse(f"imports:{act}", args=[b.id]))
        print("T034 other user", act, r.status_code)
        assert r.status_code == 404
    assert b"Waiting for your confirmation" not in c2.get(reverse("imports:index")).content
    assert Client().post(reverse("imports:confirm", args=[b.id])).status_code == 302
    assert c.get(reverse("imports:confirm", args=[b.id])).status_code == 405
    csrf = Client(enforce_csrf_checks=True); csrf.force_login(u)
    assert csrf.post(reverse("imports:confirm", args=[b.id])).status_code == 403
    # rollback: failure mid-commit
    with mock.patch.object(ImportBatch, "save", side_effect=RuntimeError("boom")):
        with pytest.raises(RuntimeError):
            c.post(reverse("imports:confirm", args=[b.id]))
    b.refresh_from_db()
    print("T034 after forced failure:", b.status, b.storage_key != "", len(files(media)), "files")
    assert b.status == "previewed" and len(files(media)) == 1 and b.committed_at is None
    # failure AFTER the write inside the transaction (post-save error) must roll back
    from apps.imports import services
    orig = services.ImportBatch.save
    def save_then_fail(self, *a, **k):
        orig(self, *a, **k); raise RuntimeError("late boom")
    with mock.patch.object(ImportBatch, "save", save_then_fail):
        with pytest.raises(RuntimeError):
            c.post(reverse("imports:confirm", args=[b.id]))
    b.refresh_from_db()
    print("T034 after save-then-fail (transaction.atomic rollback):", b.status, len(files(media)), "files")
    assert b.status == "previewed" and len(files(media)) == 1
    # confirm
    r = c.post(reverse("imports:confirm", args=[b.id]), follow=True)
    b.refresh_from_db()
    print("T034 confirm:", b.status, b.row_count, b.error_count, "files", len(files(media)), "key", repr(b.storage_key))
    assert b.status == "committed" and files(media) == []
    assert Transaction.objects.unscoped().count() == tx0
    # second confirm / cancel after confirm
    r = c.post(reverse("imports:confirm", args=[b.id]), follow=True)
    print("T034 second confirm shows:", "already finished" in r.content.decode())
    r = c.post(reverse("imports:cancel", args=[b.id]), follow=True)
    b.refresh_from_db(); assert b.status == "committed" and b.rows
    # cancel path
    post(c, "bank_statement.csv", (F / "bank_statement.csv").read_bytes())
    b2 = ImportBatch.objects.for_user(u).get(status="previewed")
    assert len(files(media)) == 1
    c.post(reverse("imports:cancel", args=[b2.id]))
    b2.refresh_from_db()
    print("T034 cancel:", b2.status, b2.rows, b2.storage_key, len(files(media)))
    assert b2.status == "cancelled" and files(media) == [] and b2.rows == []
    # new upload replaces pending
    post(c, "bank_statement.csv", (F / "bank_statement.csv").read_bytes())
    post(c, "bank_statement.csv", (F / "bank_statement.csv").read_bytes())
    print("T034 two uploads -> pending", ImportBatch.objects.for_user(u).filter(status="previewed").count(), "files", len(files(media)))
    # all-bad file stores nothing
    n_before = ImportBatch.objects.unscoped().count()
    post(c, "bank_unknown_columns.csv", (F / "bank_unknown_columns.csv").read_bytes())
    assert ImportBatch.objects.unscoped().count() == n_before
    # stage failure removes file
    with mock.patch.object(ImportBatch.objects.__class__, "create", side_effect=RuntimeError("db down")):
        pass
    # log scan
    text = "\n".join(r.getMessage() for r in caplog.records)
    for needle in ["bank_bad_rows", "Salary", "85000", "85,000", "25000", "ACME", "a@example.com", "bank_statement"]:
        if needle in text:
            print("T034 LOG LEAK", needle)
    print("T034 log lines", len(caplog.records), [r.getMessage()[:80] for r in caplog.records if "import" in r.name][:5])
