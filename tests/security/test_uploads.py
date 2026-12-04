"""T-060 / arch s.5-6: hostile uploads are refused, through the real upload endpoint, and a
refused upload leaves nothing behind (no batch row, no staged file)."""

import io
import zipfile
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from openpyxl import Workbook

from apps.imports.models import ImportBatch
from tests.security.conftest import signed_in
from tests.unit.conftest_onboarding import PNG_1X1, pdf_bytes

pytestmark = pytest.mark.django_db
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
KINDS = ["bank", "sip", "stock"]
PE_HEADER = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff\x00\x00" + b"\x00" * 300


def good_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["Date", "Description", "Debit", "Credit"])
    ws.append(["01/10/2026", "SALARY MADEUP", None, 100])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def rebuild(base: bytes, replace: dict[str, bytes] | None = None, add: dict | None = None) -> bytes:
    """Copy an xlsx, replacing or adding entries."""
    replace, add = replace or {}, add or {}
    out = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(base)) as src,
        zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst,
    ):
        for item in src.infolist():
            dst.writestr(item.filename, replace.get(item.filename, src.read(item.filename)))
        for name, data in add.items():
            dst.writestr(name, data)
    return out.getvalue()


def post_upload(user, name: str, data: bytes, kind: str = "bank"):
    return signed_in(user).post(
        reverse("imports:index"), {"kind": kind, "statement": SimpleUploadedFile(name, data)}
    )


def files_under(media) -> set:
    return {p for p in media.rglob("*") if p.is_file()}


def assert_refused(resp, user, media):
    """Refused (400, or the PDF message page), no batch row, and no new file on disk. The fixture
    user's own salary slip already sits in media, so compare against the files present at start."""
    assert resp.status_code in (400, 302), resp.status_code
    if resp.status_code == 302:  # only the PDF hook may redirect, to a message page
        assert resp.url == reverse("imports:pdf")
    assert not ImportBatch.objects.for_user(user).exists()
    stray = [p for p in files_under(media) if "slips" not in p.parts]
    assert stray == [], "refused upload left a staged file behind"


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("statement.csv", PE_HEADER),  # .exe content renamed .csv
        ("statement.csv", PNG_1X1),  # PNG named .csv
        ("statement.csv", pdf_bytes()),  # PDF where a CSV is expected
        ("statement.xlsx", pdf_bytes()),  # PDF named .xlsx
        ("statement.xlsx", PNG_1X1),
        ("statement.xlsx", b"Date,Amount\n2026-01-01,5\n"),  # CSV named .xlsx
        ("statement.csv", good_xlsx()),  # XLSX named .csv
        ("setup.exe", PE_HEADER),  # honest .exe
        ("statement.csv.exe", b"Date,Amount\n"),  # double extension
        ("statement.pdf", pdf_bytes()),  # PDF by its own name: not a statement format
        ("statement", b"Date,Amount\n"),  # no extension
    ],
)
def test_spoofed_and_wrong_file_types_are_refused(user_b, media, kind, name, data):
    assert_refused(post_upload(user_b, name, data, kind), user_b, media)


def test_real_repo_fixtures_are_refused(user_b, media):
    for name in ("wrong_type_fake.exe", "png_disguised_as_statement.csv", "notes.txt"):
        resp = post_upload(user_b, name, (FIXTURES / name).read_bytes())
        assert_refused(resp, user_b, media)


@pytest.mark.parametrize("name", ["book.xlsm", "book.xlsb", "book.xltm", "old.xls"])
def test_macro_and_legacy_extensions_refused(user_b, media, name):
    assert_refused(post_upload(user_b, name, good_xlsx()), user_b, media)


def test_xlsx_with_vba_project_refused(user_b, media):
    data = rebuild(good_xlsx(), add={"xl/vbaProject.bin": b"\xd0\xcf\x11\xe0 fake macro"})
    assert_refused(post_upload(user_b, "statement.xlsx", data), user_b, media)


def test_macro_enabled_content_type_refused(user_b, media):
    base = good_xlsx()
    with zipfile.ZipFile(io.BytesIO(base)) as z:
        ct = z.read("[Content_Types].xml").replace(
            b"spreadsheetml.sheet.main+xml", b"ms-excel.sheet.macroEnabled.main+xml"
        )
    data = rebuild(base, replace={"[Content_Types].xml": ct})
    assert_refused(post_upload(user_b, "statement.xlsx", data), user_b, media)


def test_xlsx_with_external_links_refused(user_b, media):
    data = rebuild(
        good_xlsx(),
        add={"xl/externalLinks/externalLink1.xml": b"<externalLink/>"},
    )
    assert_refused(post_upload(user_b, "statement.xlsx", data), user_b, media)


def test_zip_bomb_xlsx_refused_and_small_on_the_wire(user_b, media):
    bomb = rebuild(good_xlsx(), add={"xl/worksheets/sheet2.xml": b"\x00" * (40 * 1024 * 1024)})
    assert len(bomb) < 1024 * 1024  # tiny upload, huge expansion
    assert_refused(post_upload(user_b, "statement.xlsx", bomb), user_b, media)


def test_zip_with_too_many_entries_refused(user_b, media):
    data = rebuild(good_xlsx(), add={f"xl/media/f{i}.xml": b"<a/>" for i in range(250)})
    assert_refused(post_upload(user_b, "statement.xlsx", data), user_b, media)


def test_zip_that_is_not_a_spreadsheet_refused(user_b, media):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("evil.txt", "hello")
    assert_refused(post_upload(user_b, "statement.xlsx", out.getvalue()), user_b, media)


XXE_SHEET = (
    b'<?xml version="1.0"?>\n'
    b'<!DOCTYPE worksheet [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>\n'
    b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
    b'<row r="1"><c r="A1" t="inlineStr"><is><t>Date</t></is></c>'
    b'<c r="B1" t="inlineStr"><is><t>&xxe;</t></is></c></row></sheetData></worksheet>'
)
LAUGHS_SHEET = (
    b'<?xml version="1.0"?>\n<!DOCTYPE worksheet [<!ENTITY a "aaaaaaaaaa">'
    b'<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;"><!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;">]>'
    b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
    b'<row r="1"><c r="A1" t="inlineStr"><is><t>&c;</t></is></c></row></sheetData></worksheet>'
)


@pytest.mark.parametrize("sheet", [XXE_SHEET, LAUGHS_SHEET], ids=["xxe-file-read", "entity-bomb"])
@pytest.mark.parametrize("kind", KINDS)
def test_xxe_and_entity_bomb_xlsx_never_resolve_entities(user_b, media, sheet, kind):
    data = rebuild(good_xlsx(), replace={"xl/worksheets/sheet1.xml": sheet})
    resp = post_upload(user_b, "statement.xlsx", data, kind)
    body = resp.content.decode(errors="replace")
    assert resp.status_code != 500
    assert "root:" not in body and "/bin/" not in body  # /etc/passwd content never echoed
    assert_refused(resp, user_b, media)  # defusedxml raises, the parser reports "could not be read"


def test_defusedxml_is_active_in_openpyxl():
    import openpyxl.xml

    assert openpyxl.xml.DEFUSEDXML is True
