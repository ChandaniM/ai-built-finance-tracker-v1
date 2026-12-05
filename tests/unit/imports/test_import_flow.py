"""T-033 upload page and T-034 staging, all-or-nothing confirm, cancel, owner scoping."""

import logging
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.imports.models import ImportBatch
from apps.imports.services import BatchStateError, cancel_batch, confirm_batch
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def make_client(email="imp@example.com"):
    user = User.objects.create_user(email, PW)
    record_consent(user)
    client = Client()
    client.force_login(user)
    return client, user


def post_file(client, name, content=None):
    data = content if content is not None else (FIXTURES / name).read_bytes()
    return client.post(
        reverse("imports:index"), {"statement": SimpleUploadedFile(name, data)}, follow=True
    )


def upload_then_index(client, name):
    """Upload (lands on the mapping page since S4) and return the imports index page."""
    r = post_file(client, name)
    assert "Match your columns" in r.content.decode()
    return client.get(reverse("imports:index"))


def stored_files(media):
    folder = media / "imports"
    return sorted(folder.iterdir()) if folder.exists() else []


def test_page_needs_login():
    r = Client().get(reverse("imports:index"))
    assert r.status_code == 302 and "/accounts/login/" in r.url


def test_page_shows_upload_form():
    client, _ = make_client()
    html = client.get(reverse("imports:index")).content.decode()
    assert 'name="statement"' in html and "<h1>Imports</h1>" in html
    assert "20,000 rows" in html  # B-2: same grouping as the error text


def test_good_csv_is_staged_and_original_kept_until_confirm(media):
    client, user = make_client()
    r = upload_then_index(client, "bank_statement.csv")
    assert r.status_code == 200
    batch = ImportBatch.objects.for_user(user).get()
    assert (batch.status, batch.row_count, batch.error_count) == ("previewed", 10, 0)
    assert len(stored_files(media)) == 1
    assert "Review and confirm" in r.content.decode()


def test_bad_rows_file_shows_row_and_column_error_list():
    client, user = make_client()
    html = upload_then_index(client, "bank_bad_rows.csv").content.decode()
    batch = ImportBatch.objects.for_user(user).get()
    assert (batch.row_count, batch.error_count) == (3, 3)
    assert "Date" in html and "Not a valid date" in html and "Not a number" in html
    assert "Both Debit and Credit are empty" in html


def test_unknown_columns_reach_the_mapping_screen_with_a_zero_row_batch(media):
    """CEO decision S4: no recognisable headers -> stage a zero-row batch, user maps columns."""
    client, user = make_client()
    r = post_file(client, "bank_unknown_columns.csv")
    html = r.content.decode()
    assert r.redirect_chain and "/mapping/" in r.redirect_chain[-1][0]
    assert "Match your columns" in html and "Foo" in html and "Qux" in html
    batch = ImportBatch.objects.for_user(user).get()
    assert (batch.status, batch.row_count) == ("previewed", 0)
    assert len(stored_files(media)) == 1
    # Nothing can be confirmed from a zero-row batch.
    client.post(reverse("imports:confirm", args=[batch.id]), {"acknowledge_skip": "on"})
    batch.refresh_from_db()
    assert batch.status == "previewed"


def test_header_only_file_still_stores_nothing(media):
    client, user = make_client()
    r = post_file(client, "header_only.csv")
    assert "No usable rows found" in r.content.decode()
    assert not ImportBatch.objects.for_user(user).exists() and stored_files(media) == []


@pytest.mark.parametrize(
    "name", ["wrong_type_fake.exe", "notes.txt", "png_disguised_as_statement.csv", "empty.csv"]
)
def test_rejected_files_store_nothing(media, name):
    client, user = make_client()
    r = post_file(client, name)
    assert r.status_code == 400 and "was not accepted" in r.content.decode()
    assert not ImportBatch.objects.for_user(user).exists()
    assert stored_files(media) == []


def test_oversized_and_row_cap_files_store_nothing(media):
    client, user = make_client()
    generated = FIXTURES / "generated"
    for name, text in (
        ("oversized_10mb_plus_1.csv", "limit is 10 MB"),
        ("rows_20001.csv", "more than 20,000 rows"),
    ):
        r = client.post(
            reverse("imports:index"),
            {"statement": SimpleUploadedFile(name, (generated / name).read_bytes())},
        )
        assert r.status_code == 400 and text in r.content.decode()
    assert not ImportBatch.objects.for_user(user).exists()
    assert stored_files(media) == []


def test_missing_file_gives_message():
    client, _ = make_client()
    r = client.post(reverse("imports:index"), {})
    assert r.status_code == 400 and "Choose a CSV or XLSX" in r.content.decode()


def test_confirm_commits_batch_only_and_deletes_original(media):
    client, user = make_client()
    post_file(client, "bank_statement.xlsx")
    batch = ImportBatch.objects.for_user(user).get()
    assert len(stored_files(media)) == 1
    r = client.post(reverse("imports:confirm", args=[batch.id]), follow=True)
    batch.refresh_from_db()
    assert batch.status == "committed" and batch.committed_at is not None
    assert batch.storage_key == "" and len(batch.rows) == 10
    assert stored_files(media) == []
    assert "original file has been deleted" in r.content.decode()


def test_confirm_writes_only_the_batch_and_its_own_ledger_rows():
    """S4 (T-039) supersedes the Sprint 3 rule: confirm now writes ledger rows. The writes must be
    confined to the batch table, the ledger Transaction table and the user's default categories;
    nothing touches any other table, and every ledger row links back to this batch."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    from apps.ledger.models import Transaction

    client, user = make_client()
    post_file(client, "bank_statement.csv")
    batch = ImportBatch.objects.for_user(user).get()
    with CaptureQueriesContext(connection) as ctx:
        confirm_batch(user, batch.id)
    verbs = ("INSERT", "UPDATE", "DELETE")
    writes = [q["sql"] for q in ctx.captured_queries if q["sql"].lstrip()[:6] in verbs]
    allowed = (
        "imports_importbatch",
        "ledger_transaction",
        "ledger_category",
        "salary_salarymatch",  # T-119: the salary check runs inside the commit
    )
    assert writes and all(any(t in w for t in allowed) for w in writes), writes
    assert any("ledger_transaction" in w for w in writes)
    txns = Transaction.objects.for_user(user)
    assert txns.count() == 10 and all(t.import_batch_id == batch.id for t in txns)
    assert all(t.source == "import" for t in txns)


def test_confirm_is_all_or_nothing(media, monkeypatch):
    client, user = make_client()
    post_file(client, "bank_statement.csv")
    batch = ImportBatch.objects.for_user(user).get()

    def boom(self, *a, **k):
        raise RuntimeError("simulated database failure")

    monkeypatch.setattr(ImportBatch, "save", boom)
    with pytest.raises(RuntimeError):
        confirm_batch(user, batch.id)
    monkeypatch.undo()
    batch.refresh_from_db()
    assert batch.status == "previewed" and batch.committed_at is None
    assert batch.storage_key != "" and len(stored_files(media)) == 1


def test_confirm_twice_is_refused():
    client, user = make_client()
    post_file(client, "bank_statement.csv")
    batch = ImportBatch.objects.for_user(user).get()
    confirm_batch(user, batch.id)
    with pytest.raises(BatchStateError):
        confirm_batch(user, batch.id)
    r = client.post(reverse("imports:confirm", args=[batch.id]), follow=True)
    assert "already finished" in r.content.decode()


def test_cancel_deletes_file_and_staged_rows(media):
    client, user = make_client()
    post_file(client, "bank_statement.csv")
    batch = ImportBatch.objects.for_user(user).get()
    client.post(reverse("imports:cancel", args=[batch.id]))
    batch.refresh_from_db()
    assert batch.status == "cancelled" and batch.rows == [] and batch.storage_key == ""
    assert (batch.row_count, batch.error_count) == (0, 0)  # B-3: no stale counts
    assert stored_files(media) == []
    with pytest.raises(BatchStateError):
        cancel_batch(user, batch.id)


def test_second_upload_supersedes_the_pending_one(media):
    client, user = make_client()
    post_file(client, "bank_statement.csv")
    post_file(client, "bank_bad_rows.csv")
    statuses = sorted(ImportBatch.objects.for_user(user).values_list("status", flat=True))
    assert statuses == ["cancelled", "previewed"]
    assert len(stored_files(media)) == 1


def test_other_users_batch_is_404_and_untouched(media):
    a_client, a = make_client("a@example.com")
    b_client, _ = make_client("b@example.com")
    post_file(a_client, "bank_statement.csv")
    batch = ImportBatch.objects.for_user(a).get()
    for action in ("confirm", "cancel"):
        assert b_client.post(reverse(f"imports:{action}", args=[batch.id])).status_code == 404
    batch.refresh_from_db()
    assert batch.status == "previewed" and len(stored_files(media)) == 1
    assert "Review and confirm" not in b_client.get(reverse("imports:index")).content.decode()


def test_confirm_requires_post():
    client, user = make_client()
    post_file(client, "bank_statement.csv")
    batch = ImportBatch.objects.for_user(user).get()
    assert client.get(reverse("imports:confirm", args=[batch.id])).status_code == 405


def test_logs_never_contain_file_contents_or_amounts(caplog):
    client, _ = make_client()
    with caplog.at_level(logging.DEBUG):
        post_file(client, "bank_statement.csv")
        batch = ImportBatch.objects.unscoped().get()
        client.post(reverse("imports:confirm", args=[batch.id]))
    text = caplog.text
    for needle in ("SALARY FAKECORP", "85000", "bank_statement", "3200.50"):
        assert needle not in text
