"""T-032: upload safety. Caps, content sniffing, allow-list, macros, links, zip bomb."""

import io
import zipfile
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook

from apps.imports.safety import UploadRejected, check_upload

FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"
GENERATED = FIXTURES / "generated"


def up(path: Path, name: str | None = None) -> SimpleUploadedFile:
    return SimpleUploadedFile(name or path.name, path.read_bytes())


def xlsx_bytes() -> bytes:
    wb = Workbook()
    wb.active.append(["Date", "Description", "Debit", "Credit"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def with_extra_entry(base: bytes, name: str, payload: bytes) -> bytes:
    out = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(base)) as src,
        zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst,
    ):
        for item in src.infolist():
            dst.writestr(item, src.read(item.filename))
        dst.writestr(name, payload)
    return out.getvalue()


@pytest.mark.parametrize(
    ("name", "fmt"),
    [("bank_statement.csv", "csv"), ("bank_statement.xlsx", "xlsx"), ("bank_bad_rows.csv", "csv")],
)
def test_valid_fixtures_accepted(name, fmt):
    assert check_upload(up(FIXTURES / name)).fmt == fmt


def test_header_only_is_a_valid_upload():
    assert check_upload(up(FIXTURES / "header_only.csv")).fmt == "csv"


@pytest.mark.parametrize("name", ["wrong_type_fake.exe", "notes.txt"])
def test_wrong_extension_rejected(name):
    with pytest.raises(UploadRejected, match="not accepted"):
        check_upload(up(FIXTURES / name))


def test_png_disguised_as_csv_rejected_by_content():
    with pytest.raises(UploadRejected, match="not a text or spreadsheet"):
        check_upload(up(FIXTURES / "png_disguised_as_statement.csv"))


def test_exe_content_named_csv_rejected():
    # Fixture text file "MZ FAKE..." is plain text (libmagic says text), so it is a CSV that
    # fails later at the column check. A real PE header (binary) is refused at sniffing.
    data = b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff" + b"\x00" * 200
    with pytest.raises(UploadRejected, match="not a text or spreadsheet"):
        check_upload(SimpleUploadedFile("statement.csv", data))


def test_csv_content_named_xlsx_rejected():
    data = (FIXTURES / "bank_statement.csv").read_bytes()
    with pytest.raises(UploadRejected, match="do not match"):
        check_upload(SimpleUploadedFile("statement.xlsx", data))


def test_xlsx_content_named_csv_rejected():
    with pytest.raises(UploadRejected, match="do not match"):
        check_upload(SimpleUploadedFile("statement.csv", xlsx_bytes()))


def test_empty_file_rejected():
    with pytest.raises(UploadRejected, match="empty"):
        check_upload(up(FIXTURES / "empty.csv"))


def test_oversized_10mb_plus_1_rejected_on_size():
    path = GENERATED / "oversized_10mb_plus_1.csv"
    assert path.stat().st_size == 10 * 1024 * 1024 + 1
    with pytest.raises(UploadRejected, match="limit is 10 MB") as exc:
        check_upload(up(path))
    assert "just over 10 MB" in str(exc.value) and "10.0 MB" not in str(exc.value)  # B-1


def test_exactly_at_size_cap_is_accepted():
    limit = 10 * 1024 * 1024
    head = b"Date,Description,Debit,Credit\n"
    body = head + b"x" * (limit - len(head))
    assert check_upload(SimpleUploadedFile("a.csv", body)).fmt == "csv"


def test_declared_size_cannot_hide_a_big_body(monkeypatch):
    big = SimpleUploadedFile("a.csv", b"a,b\n" + b"x" * (10 * 1024 * 1024 + 10))
    big.size = 100  # lie about the size
    with pytest.raises(UploadRejected, match="over the 10 MB"):
        check_upload(big)


@pytest.mark.parametrize("name", ["macro.xlsm", "old.xls", "bin.xlsb"])
def test_macro_and_legacy_extensions_rejected(name):
    with pytest.raises(UploadRejected, match="Macro-enabled"):
        check_upload(SimpleUploadedFile(name, xlsx_bytes()))


def test_xlsx_with_vba_project_rejected():
    data = with_extra_entry(xlsx_bytes(), "xl/vbaProject.bin", b"fake macro payload")
    with pytest.raises(UploadRejected, match="macros"):
        check_upload(SimpleUploadedFile("a.xlsx", data))


def test_xlsx_with_external_link_rejected():
    data = with_extra_entry(xlsx_bytes(), "xl/externalLinks/externalLink1.xml", b"<x/>")
    with pytest.raises(UploadRejected, match="links to other files"):
        check_upload(SimpleUploadedFile("a.xlsx", data))


def test_zip_that_is_not_xlsx_rejected():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("hello.txt", "hi")
    with pytest.raises(UploadRejected, match="not an XLSX"):
        check_upload(SimpleUploadedFile("a.xlsx", out.getvalue()))


def test_zip_bomb_xlsx_rejected():
    data = with_extra_entry(xlsx_bytes(), "xl/worksheets/sheet9.xml", b"0" * (60 * 1024 * 1024))
    assert len(data) < 1024 * 1024  # small upload, huge when expanded
    with pytest.raises(UploadRejected, match="expand"):
        check_upload(SimpleUploadedFile("a.xlsx", data))


def test_corrupt_zip_rejected():
    with pytest.raises(UploadRejected, match="damaged"):
        check_upload(SimpleUploadedFile("a.xlsx", b"PK\x03\x04" + b"junk" * 50))


def test_rejection_messages_never_echo_file_name_or_content():
    secret_name = "my-secret-account-9876.exe"  # pragma: allowlist secret
    with pytest.raises(UploadRejected) as exc:
        check_upload(SimpleUploadedFile(secret_name, b"MZ 9876543210"))
    assert "9876" not in str(exc.value)
