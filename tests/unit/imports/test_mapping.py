"""T-035 column mapping: guess, confirm or correct, saved per user, nothing in the ledger."""

from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.imports import mapping as m
from apps.imports.models import ImportBatch
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent.parent / "fixtures"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def make_client(email="map@example.com"):
    user = User.objects.create_user(email, PW)
    record_consent(user)
    client = Client()
    client.force_login(user)
    return client, user


def newest(user):
    return ImportBatch.objects.for_user(user).order_by("-created_at").first()


def upload(client, name="bank_statement.csv", data=None):
    data = data if data is not None else (FIXTURES / name).read_bytes()
    return client.post(reverse("imports:index"), {"statement": SimpleUploadedFile(name, data)})


def test_guess_maps_known_headers():
    assert m.guess(["Txn Date", "Narration", "Withdrawal Amt", "Deposit Amt", "Balance"]) == {
        "date": 0,
        "description": 1,
        "debit": 2,
        "credit": 3,
    }


def test_upload_goes_to_mapping_and_shows_guess():
    client, user = make_client()
    r = upload(client)
    batch = newest(user)
    assert r.status_code == 302 and r.url == reverse("imports:mapping", args=[batch.pk])
    html = client.get(r.url).content.decode()
    assert "<h1>Match your columns</h1>" in html
    assert html.count("Matched") == 4  # Date, Description, Debit, Credit
    assert "Balance" in html and "Ignored" in html
    assert "01/10/2026" in html  # example from the first data row
    assert 'aria-label="Import progress"' in html and "<caption" in html
    assert "<label" in html and 'for="col_0"' in html


def test_unknown_column_is_flagged():
    client, user = make_client()
    data = b"Date,Description,Debit,Credit,Mystery\n01/10/2026,A,10.00,,zzz\n"
    upload(client, "x.csv", data)
    html = client.get(reverse("imports:mapping", args=[newest(user).pk])).content
    text = html.decode()
    assert "Not recognised" in text and "1 column not recognised" in text


def test_post_valid_mapping_reparses_and_goes_to_preview():
    client, user = make_client()
    # Indian grouping and dd/mm/yyyy, with headers the guesser does not know. Staging needs a
    # parse with rows, so upload a valid file first, then swap the stored original.
    data = (
        b'Date,Narr,Money In,Money Out\n01/10/2026,Salary,"1,50,000.00",\n'
        b'02/10/2026,Rent,,"25,000.00"\n'
    )
    upload(client)
    batch = newest(user)
    m.file_path(batch.storage_key).write_bytes(data)
    url = reverse("imports:mapping", args=[batch.pk])
    posted = {"col_0": "date", "col_1": "description", "col_2": "credit", "col_3": "debit"}
    r = client.post(url, posted)
    assert r.status_code == 302 and r.url == reverse("imports:preview", args=[batch.pk])
    batch.refresh_from_db()
    assert batch.row_count == 2
    assert batch.rows[0]["direction"] == "in" and batch.rows[0]["amount"] == "150000.00"
    assert batch.rows[1]["direction"] == "out" and batch.rows[1]["date"] == "2026-10-02"
    assert batch.column_mapping == {
        "date": "Date",
        "description": "Narr",
        "credit": "Money In",
        "debit": "Money Out",
    }


def test_resaving_mapping_keeps_tags_for_rows_that_still_exist_b5():
    client, user = make_client()
    upload(client)
    batch = newest(user)
    assert batch.rows
    first, second = batch.rows[0]["row"], batch.rows[1]["row"]
    client.post(
        reverse("imports:preview_tags", args=[batch.pk]),
        {f"tag_{first}": "transfer", f"tag_{second}": "investment"},
    )
    url = reverse("imports:mapping", args=[batch.pk])
    posted = {"col_0": "date", "col_1": "description", "col_2": "debit", "col_3": "credit"}
    r = client.post(url, posted)
    assert r.status_code == 302
    batch.refresh_from_db()
    tags = {x["row"]: x.get("tag") for x in batch.rows if x.get("tag")}
    assert tags == {first: "transfer", second: "investment"}


def test_post_missing_or_duplicate_field_is_refused():
    client, user = make_client()
    upload(client)
    batch = newest(user)
    before = (batch.row_count, batch.rows)
    url = reverse("imports:mapping", args=[batch.pk])
    r = client.post(url, {"col_0": "date", "col_1": "description", "col_2": "debit"})
    assert r.status_code == 400 and "Still needed: Credit." in r.content.decode()
    r = client.post(url, {"col_0": "date", "col_1": "date", "col_2": "debit", "col_3": "credit"})
    body = r.content.decode()
    assert r.status_code == 400 and "chosen for two columns" in body
    assert "Still needed: Description." in body
    batch.refresh_from_db()
    assert (batch.row_count, batch.rows) == before  # refused posts change nothing


def test_mapping_is_saved_per_user_and_reused():
    client, user = make_client()
    ImportBatch.objects.create(
        user=user,
        kind=ImportBatch.BANK,
        status=ImportBatch.COMMITTED,
        source_format="csv",
        file_sha256="0" * 64,
        committed_at=timezone.now(),
        column_mapping={
            "date": "When",
            "description": "Memo",
            "debit": "Out",
            "credit": "In",
        },
    )
    headers = ["Memo", "When", "In", "Out", "Bal"]
    assert m.saved_mapping(user, headers) == {"date": 1, "description": 0, "credit": 2, "debit": 3}
    assert m.saved_mapping(user, ["Date", "Description"]) == {}  # headers absent: not used
    other = User.objects.create_user("other@example.com", PW)
    assert m.saved_mapping(other, headers) == {}  # never another user's


def test_other_users_batch_is_404_and_login_required():
    client, user = make_client()
    upload(client)
    batch = newest(user)
    intruder, _ = make_client("intruder@example.com")
    assert intruder.get(reverse("imports:mapping", args=[batch.pk])).status_code == 404
    assert Client().get(reverse("imports:mapping", args=[batch.pk])).status_code == 302


def test_mapping_saves_nothing_to_the_ledger():
    client, user = make_client()
    upload(client)
    batch = newest(user)
    url = reverse("imports:mapping", args=[batch.pk])
    client.get(url)
    client.post(url, {"col_0": "date", "col_1": "description", "col_2": "debit", "col_3": "credit"})
    assert Transaction.objects.unscoped().count() == 0


def test_missing_original_file_redirects_with_message(media):
    client, user = make_client()
    upload(client)
    batch = newest(user)
    m.file_path(batch.storage_key).unlink()
    r = client.get(reverse("imports:mapping", args=[batch.pk]))
    assert r.status_code == 302 and r.url == reverse("imports:index")
