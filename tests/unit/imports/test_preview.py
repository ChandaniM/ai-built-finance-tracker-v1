"""T-036 preview: rows, failed rows with reasons, confirm-with-errors choice, nothing saved."""

from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.imports import preview as p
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


def make_client(email="prev@example.com"):
    user = User.objects.create_user(email, PW)
    record_consent(user)
    client = Client()
    client.force_login(user)
    return client, user


def staged(client, name="bank_statement.csv", data=None):
    data = data if data is not None else (FIXTURES / name).read_bytes()
    client.post(reverse("imports:index"), {"statement": SimpleUploadedFile(name, data)})
    batch = ImportBatch.objects.unscoped().order_by("-created_at").first()
    return batch, reverse("imports:preview", args=[batch.pk])


def test_clean_file_shows_rows_totals_and_plain_confirm():
    client, _ = make_client()
    batch, url = staged(client)
    html = client.get(url).content.decode()
    assert "<h1>Review your import</h1>" in html and "Nothing has been saved yet" in html
    assert "01/10/2026" in html and "SALARY FAKECORP PVT LTD" in html  # dd/mm/yyyy
    assert "₹85,000" in html  # Indian grouping
    assert "Credit (money in)" in html and "Debit (money out)" in html  # words, not colour
    assert "<caption" in html and 'scope="col"' in html
    assert f"Import {batch.row_count} row" in html and "acknowledge_skip" not in html
    assert reverse("imports:bank_confirm", args=[batch.pk]) in html


def test_indian_grouping_of_large_amounts():
    client, _ = make_client()
    data = b'Date,Description,Debit,Credit\n01/10/2026,BONUS,,"12,34,567.50"\n'
    _, url = staged(client, "big.csv", data)
    assert "₹12,34,567.50" in client.get(url).content.decode()


def test_confirm_with_errors_needs_acknowledgement_and_offers_fix():
    client, _ = make_client()
    batch, url = staged(client, "bank_bad_rows.csv")
    html = client.get(url).content.decode()
    skipped = p.skipped_rows(batch)
    assert skipped == 3 and batch.row_count == 3
    assert f"Import {batch.row_count} rows, skip {skipped}" in html
    assert 'name="acknowledge_skip"' in html and " required" in html
    assert "Fix the file and upload again" in html and "kept until you decide" in html
    assert "Not a valid date" in html and "Not a number" in html  # reasons shown
    assert "Enter expenses by hand" in html and "Cancel and delete file" in html
    assert "abc" not in html.split("Rows and columns we could not read")[1]  # no cell echo


def test_unknown_column_only_needs_no_acknowledgement_on_either_side():
    # Rule (CEO, S4): acknowledgement iff rows would be skipped. An ignored column skips no row.
    client, _ = make_client()
    data = b"Date,Description,Debit,Credit,Mystery\n01/10/2026,A,10.00,,zzz\n"
    batch, url = staged(client, "x.csv", data)
    html = client.get(url).content.decode()
    assert batch.error_count > 0 and p.skipped_rows(batch) == 0
    assert 'name="acknowledge_skip"' not in html and ", skip" not in html
    client.post(reverse("imports:bank_confirm", args=[batch.pk]))  # no tick needed
    batch.refresh_from_db()
    assert batch.status == ImportBatch.COMMITTED


def test_confirm_form_round_trip_with_acknowledgement():
    client, _ = make_client()
    batch, url = staged(client, "bank_bad_rows.csv")
    confirm = reverse("imports:bank_confirm", args=[batch.pk])
    client.post(confirm)  # no tick: refused, nothing imported
    batch.refresh_from_db()
    assert batch.status == ImportBatch.PREVIEWED
    client.post(confirm, {"acknowledge_skip": "on"})
    batch.refresh_from_db()
    assert batch.status == ImportBatch.COMMITTED


def test_masks_account_numbers_in_descriptions():
    client, _ = make_client()
    data = b"Date,Description,Debit,Credit\n01/10/2026,NEFT TO 123456789012,10.00,\n"
    batch, url = staged(client, "acct.csv", data)
    html = client.get(url).content.decode()
    assert "XXXXXXXX9012" in html and "123456789012" not in html
    assert batch.rows[0]["description"] == "NEFT TO 123456789012"  # stored as read; UI masks


def test_problems_only_filter_hides_good_rows():
    client, _ = make_client()
    _, url = staged(client, "bank_bad_rows.csv")
    html = client.get(url + "?show=problems").content.decode()
    assert "GOOD ROW ONE" not in html and "Not a valid date" in html


def test_no_rows_ready_has_no_confirm_but_has_ways_out():
    client, _ = make_client()
    batch, url = staged(client)
    batch.rows, batch.row_count = [], 0
    batch.save()
    html = client.get(url).content.decode()
    assert "We could not read any rows" in html
    assert "bank-confirm" not in html
    assert "Enter expenses by hand" in html and "Download the CSV template" in html


def test_preview_saves_nothing_and_is_get_only():
    client, _ = make_client()
    batch, url = staged(client)
    before = (batch.row_count, batch.status, batch.rows)
    client.get(url)
    assert client.post(url).status_code == 405
    batch.refresh_from_db()
    assert (batch.row_count, batch.status, batch.rows) == before
    assert Transaction.objects.unscoped().count() == 0


def test_scoping_login_and_finished_batch():
    client, _ = make_client()
    batch, url = staged(client)
    intruder, _ = make_client("intruder@example.com")
    assert intruder.get(url).status_code == 404
    assert Client().get(url).status_code == 302
    client.post(reverse("imports:cancel", args=[batch.pk]))
    r = client.get(url)
    assert r.status_code == 302 and r.url == reverse("imports:index")


def test_paging_and_skipped_count_when_error_list_is_capped():
    client, user = make_client()
    lines = ["Date,Description,Debit,Credit"]
    lines += [f"01/10/2026,ROW {i},{i + 1}.00," for i in range(120)]
    batch, url = staged(client, "many.csv", "\n".join(lines).encode())
    html = client.get(url).content.decode()
    assert "Page 1 of 3" in html and "ROW 119" not in html
    assert "ROW 119" in client.get(url + "?page=3").content.decode()
    # Error list capped: the true skipped count comes from re-reading the file.
    cap = p.mapping.parser.MAX_ERRORS_KEPT
    bad = ["Date,Description,Debit,Credit"] + ["xx,BAD,1.00,"] * (cap + 5)
    bad += ["01/10/2026,OK,1.00,"]
    batch2, _ = staged(client, "bad.csv", "\n".join(bad).encode())
    assert batch2.error_count > len(batch2.row_errors)
    assert p.skipped_rows(batch2) == cap + 5
