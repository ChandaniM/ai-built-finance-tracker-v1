"""T-025: salary slip checks by content, 10 MB cap, private storage, owner-only download."""

import hashlib
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.documents.models import Document
from apps.documents.services import UploadError, check_slip, store_slip
from apps.profiles.models import record_consent
from tests.unit.conftest_onboarding import JPEG_MIN, PNG_1X1, pdf_bytes, upload

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
MB = 1024 * 1024


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


@pytest.mark.parametrize(
    ("name", "content", "mime"),
    [
        ("slip.pdf", pdf_bytes(), "application/pdf"),
        ("slip.png", PNG_1X1, "image/png"),
        ("slip.jpg", JPEG_MIN, "image/jpeg"),
    ],
)
def test_allowed_types_accepted_by_content(name, content, mime):
    assert check_slip(upload(name, content)) == mime


def test_type_comes_from_content_not_extension():
    # a PNG named .pdf is accepted as what it really is; a text file named .pdf is refused
    assert check_slip(upload("a.pdf", PNG_1X1)) == "image/png"
    with pytest.raises(UploadError, match="not a PDF, JPG or PNG"):
        check_slip(upload("a.pdf", b"just some text, not a pdf"))


def test_exe_fixture_rejected():
    data = (FIXTURES / "wrong_type_fake.exe").read_bytes()
    with pytest.raises(UploadError, match="not a PDF, JPG or PNG"):
        check_slip(upload("wrong_type_fake.exe", data))


def test_real_pe_header_with_pdf_extension_rejected():
    with pytest.raises(UploadError):
        check_slip(upload("salary.pdf", b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 200))


def test_size_limit_is_10_mb_inclusive():
    check_slip(upload("ok.pdf", pdf_bytes(10 * MB)))  # exactly 10 MB passes
    with pytest.raises(UploadError, match="limit is 10 MB"):
        check_slip(upload("big.pdf", pdf_bytes(10 * MB + 1)))
    with pytest.raises(UploadError, match="25.0 MB"):
        check_slip(upload("huge.pdf", pdf_bytes(25 * MB)))


def test_empty_file_rejected():
    with pytest.raises(UploadError, match="empty"):
        check_slip(upload("e.pdf", b""))


def test_store_writes_random_key_outside_static_with_sha256(media, settings):
    u = User.objects.create_user("s@example.com", PW)
    content = pdf_bytes(2 * MB)
    doc = store_slip(u, upload("My Payslip Nov.pdf", content), "application/pdf")
    stored = list(media.rglob("*"))
    files = [p for p in stored if p.is_file()]
    assert len(files) == 1
    assert "payslip" not in files[0].name.lower()  # original name never used
    assert files[0].name == doc.storage_key and doc.storage_key.endswith(".pdf")
    assert len(doc.storage_key) > 40  # random, unguessable
    assert doc.sha256 == hashlib.sha256(content).hexdigest()
    assert doc.size_bytes == len(content) and doc.mime == "application/pdf"
    static_dirs = [Path(settings.STATIC_ROOT), *map(Path, settings.STATICFILES_DIRS)]
    assert not any(Path(media).is_relative_to(d) for d in static_dirs)


def test_row_failure_removes_file(media, monkeypatch):
    u = User.objects.create_user("t@example.com", PW)

    def boom(**kw):
        raise RuntimeError("db down")

    monkeypatch.setattr(Document.objects, "create", boom)
    with pytest.raises(RuntimeError):
        store_slip(u, upload("x.pdf", pdf_bytes()), "application/pdf")
    assert [p for p in media.rglob("*") if p.is_file()] == []


def _client(email):
    u = User.objects.create_user(email, PW)
    record_consent(u)
    c = Client()
    c.force_login(u)
    return u, c


def test_owner_downloads_own_slip_with_safe_headers():
    u, c = _client("o@example.com")
    doc = store_slip(u, upload("s.pdf", pdf_bytes()), "application/pdf")
    r = c.get(reverse("documents:download", args=[doc.id]))
    assert r.status_code == 200
    assert b"".join(r.streaming_content).startswith(b"%PDF-")
    assert r["Content-Type"] == "application/pdf"
    assert r["X-Content-Type-Options"] == "nosniff"
    assert r["Content-Disposition"].startswith("attachment")
    assert "no-store" in r["Cache-Control"]


def test_user_a_cannot_download_user_b_slip():
    ub, _cb = _client("b@example.com")
    doc = store_slip(ub, upload("s.pdf", pdf_bytes()), "application/pdf")
    _ua, ca = _client("a@example.com")
    assert ca.get(reverse("documents:download", args=[doc.id])).status_code == 404


def test_anonymous_cannot_download():
    u, _ = _client("z@example.com")
    doc = store_slip(u, upload("s.pdf", pdf_bytes()), "application/pdf")
    r = Client().get(reverse("documents:download", args=[doc.id]))
    assert r.status_code == 302 and "/accounts/login/" in r.url


def test_media_is_not_reachable_as_a_static_or_media_url(media):
    u, c = _client("m@example.com")
    doc = store_slip(u, upload("s.pdf", pdf_bytes()), "application/pdf")
    for url in (f"/media/slips/{doc.storage_key}", f"/static/slips/{doc.storage_key}"):
        assert c.get(url).status_code == 404
