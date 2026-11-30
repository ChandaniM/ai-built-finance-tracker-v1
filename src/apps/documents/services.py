"""Upload checks and private storage (T-025, FR-4, FR-24, arch s.5).

Type is decided from the file CONTENT (libmagic), never the extension or the browser's
Content-Type. Files get a random name and live under MEDIA_ROOT, outside any web path.
Nothing here logs file names or contents.
"""

from __future__ import annotations

import hashlib
import secrets
from pathlib import Path

from django.conf import settings

from .models import Document

ALLOWED_SLIP_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}
SLIPS_DIR = "slips"


class UploadError(Exception):
    """Upload refused. `str(exc)` is the plain-language reason shown to the user."""


def check_slip(upload) -> str:
    """Validate an uploaded salary slip. Returns the sniffed mime type or raises UploadError."""
    size = upload.size
    if size == 0:
        raise UploadError("That file is empty. Choose a PDF, JPG or PNG salary slip.")
    if size > settings.MAX_UPLOAD_BYTES:
        mb = size / (1024 * 1024)
        raise UploadError(f"That file is {mb:.1f} MB. The limit is 10 MB.")
    upload.seek(0)
    head = upload.read(4096)
    upload.seek(0)
    import magic  # lazy: needs the libmagic system library (installed in the Docker image)

    mime = magic.from_buffer(head, mime=True)
    if mime not in ALLOWED_SLIP_TYPES:
        raise UploadError("That file is not a PDF, JPG or PNG. Only those three are accepted.")
    return mime


def slip_path(storage_key: str) -> Path:
    return Path(settings.MEDIA_ROOT) / SLIPS_DIR / storage_key


def store_slip(user, upload, mime: str) -> Document:
    """Write the file under a random key and create its row. Removes the file if the row fails."""
    key = secrets.token_hex(24) + ALLOWED_SLIP_TYPES[mime]
    path = slip_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    written = 0
    upload.seek(0)
    try:
        with path.open("xb") as out:
            for chunk in upload.chunks():
                digest.update(chunk)
                written += len(chunk)
                out.write(chunk)
        return Document.objects.create(
            user=user,
            kind=Document.SALARY_SLIP,
            storage_key=key,
            sha256=digest.hexdigest(),
            mime=mime,
            size_bytes=written,
        )
    except Exception:
        path.unlink(missing_ok=True)
        raise


def remove_stored_file(doc: Document) -> None:
    slip_path(doc.storage_key).unlink(missing_ok=True)
