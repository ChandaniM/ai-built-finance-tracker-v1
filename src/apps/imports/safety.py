"""Upload safety for statement imports (T-032, FR-4, FR-24, arch s.5 steps 1-2, s.6).

Everything happens in memory. Nothing is written to disk or the database here, so a rejected
upload leaves nothing behind. Type is decided from the file CONTENT (libmagic for text, zip
structure for XLSX); the extension must agree with the content but is never trusted alone.
File names and contents are never logged and never put in an error message.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

from django.conf import settings

ALLOWED_EXTENSIONS = {".csv": "csv", ".xlsx": "xlsx"}
TEXT_MIMES = {"text/plain", "text/csv", "application/csv"}

# Zip-bomb guard (XLSX is a zip): limits on what the archive may expand to.
MAX_ZIP_ENTRIES = 200
MAX_UNCOMPRESSED_FACTOR = 5  # total expanded size <= 5 x the 10 MB upload cap
MAX_ENTRY_RATIO = 100  # a single entry over 1 MB may not expand more than 100 x
RATIO_MIN_BYTES = 1024 * 1024

SPREADSHEET_HINT = "Upload a CSV or XLSX file."


class UploadRejected(Exception):
    """Upload refused. `str(exc)` is the plain-language reason shown to the user."""


@dataclass(frozen=True)
class CheckedUpload:
    fmt: str  # "csv" or "xlsx"
    data: bytes


def _limit_bytes() -> int:
    return settings.IMPORTS["MAX_FILE_BYTES"]


def max_rows() -> int:
    return settings.IMPORTS["MAX_ROWS"]


def _extension(name: str) -> str:
    dot = name.rfind(".")
    return name[dot:].lower() if dot != -1 else ""


def check_upload(upload) -> CheckedUpload:
    """Validate an uploaded statement. Returns the bytes and detected format, or raises."""
    limit = _limit_bytes()
    ext = _extension(getattr(upload, "name", "") or "")
    if ext in {".xlsm", ".xlsb", ".xltm", ".xls"}:
        raise UploadRejected(
            "Macro-enabled and old Excel files are not accepted. Save it as .xlsx or .csv."
        )
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadRejected(f"That file type is not accepted. {SPREADSHEET_HINT}")
    if upload.size == 0:
        raise UploadRejected("That file is empty. Choose a statement with at least one row.")
    if upload.size > limit:
        size_mb = upload.size / (1024 * 1024)
        limit_mb = limit // (1024 * 1024)
        # Never show "10.0 MB" against a "10 MB" limit: that reads as equal, not over.
        how_big = (
            f"{size_mb:.1f} MB" if round(size_mb, 1) > limit_mb else f"just over {limit_mb} MB"
        )
        raise UploadRejected(f"That file is {how_big}. The limit is {limit_mb} MB.")
    upload.seek(0)
    data = upload.read(limit + 1)  # never read more than the cap, whatever size was declared
    upload.seek(0)
    if len(data) > limit:
        raise UploadRejected(f"That file is over the {limit // (1024 * 1024)} MB limit.")
    if not data:
        raise UploadRejected("That file is empty. Choose a statement with at least one row.")

    if data[:4] == b"PK\x03\x04":
        _check_xlsx_zip(data)
        detected = "xlsx"
    else:
        _check_text(data)
        detected = "csv"
    if detected != ALLOWED_EXTENSIONS[ext]:
        raise UploadRejected(
            f"The file contents do not match its {ext} extension. {SPREADSHEET_HINT}"
        )
    return CheckedUpload(fmt=detected, data=data)


def _check_text(data: bytes) -> None:
    import magic  # lazy: needs the libmagic system library (installed in the Docker image)

    mime = magic.from_buffer(data[:4096], mime=True)
    if mime not in TEXT_MIMES or b"\x00" in data[:4096]:
        raise UploadRejected(f"That file is not a text or spreadsheet file. {SPREADSHEET_HINT}")
    decode_text(data)  # raises UploadRejected if it is not readable text


def decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UploadRejected("That file's text encoding could not be read. Save it as UTF-8 CSV.")


def _check_xlsx_zip(data: bytes) -> None:
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise UploadRejected("That file is damaged or is not a real XLSX spreadsheet.") from exc
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise UploadRejected("That spreadsheet has an unusual structure and was refused.")
        names = {i.filename for i in infos}
        if "xl/workbook.xml" not in names or "[Content_Types].xml" not in names:
            raise UploadRejected("That file is a zip archive but not an XLSX spreadsheet.")
        lowered = {n.lower() for n in names}
        if "xl/vbaproject.bin" in lowered or any(n.startswith("xl/macrosheets/") for n in lowered):
            raise UploadRejected("Spreadsheets with macros are not accepted. Save a plain .xlsx.")
        if any(n.startswith("xl/externallinks/") for n in lowered):
            raise UploadRejected("Spreadsheets with links to other files are not accepted.")
        total = 0
        for info in infos:
            total += info.file_size
            if info.file_size > RATIO_MIN_BYTES and info.file_size > MAX_ENTRY_RATIO * max(
                info.compress_size, 1
            ):
                raise UploadRejected("That spreadsheet expands abnormally and was refused.")
        if total > MAX_UNCOMPRESSED_FACTOR * _limit_bytes():
            raise UploadRejected("That spreadsheet expands to too much data and was refused.")
        content_types = zf.read("[Content_Types].xml")
    if b"macroEnabled" in content_types:
        raise UploadRejected("Spreadsheets with macros are not accepted. Save a plain .xlsx.")
