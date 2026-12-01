"""T-040 bank import commit end to end (DB-backed, no live server needed).

Proves: ledger totals match the fixtures README hand calculation, all-or-nothing with a FORCED
mid-commit failure (rows really written, then rolled back), the original file is deleted only on
success, confirm-with-errors needs the acknowledgement, and owner scoping.
"""

from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Sum
from django.test import Client
from django.urls import reverse

from apps.imports import bank_commit, tags
from apps.imports.models import ImportBatch
from apps.imports.services import confirm_batch, file_path
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def make_client(email="bank@example.com", **kw):
    user = User.objects.create_user(email, PW)
    record_consent(user)
    client = Client(**kw)
    client.force_login(user)
    return client, user


def stage(client, user, name="bank_statement.csv"):
    """Upload through the real upload view; returns the staged batch."""
    data = (FIXTURES / name).read_bytes()
    client.post(reverse("imports:index"), {"statement": SimpleUploadedFile(name, data)})
    return ImportBatch.objects.for_user(user).get(status=ImportBatch.PREVIEWED)


def tag_rows(batch, mapping):
    """Simulates the preview screen (Track A) tagging rows by data-row number."""
    for r in batch.rows:
        if r["row"] in mapping:
            r["tag"] = mapping[r["row"]]
    batch.save(update_fields=["rows"])


def total(user, **flt):
    return Transaction.objects.for_user(user).filter(**flt).aggregate(t=Sum("amount"))[
        "t"
    ] or Decimal("0.00")


def confirm_url(batch):
    return reverse("imports:bank_confirm", kwargs={"batch_id": batch.pk})


# README rows: 5 = transfer to own savings, 6 = SIP auto debit
README_TAGS = {5: tags.TRANSFER, 6: tags.INVESTMENT}


def test_fixture_commit_matches_readme_hand_calculation(media):
    client, user = make_client()
    batch = stage(client, user)
    key = batch.storage_key
    assert file_path(key).exists()
    tag_rows(batch, README_TAGS)

    r = client.post(confirm_url(batch))
    assert r.status_code == 302

    assert Transaction.objects.for_user(user).count() == 10
    earnings = total(user, type="income")
    spending = total(user, type="expense")
    assert earnings == Decimal("85620.00")  # salary + interest + refund
    assert spending == Decimal("31400.50")  # 46,400.50 debits - 10,000 transfer - 5,000 SIP
    assert total(user, type="transfer") == Decimal("10000.00")
    assert total(user, type="investment") == Decimal("5000.00")
    assert earnings - spending == Decimal("54219.50")
    assert total(user, direction="out") == Decimal("46400.50")
    batch.refresh_from_db()
    assert batch.status == "committed" and batch.storage_key == ""
    assert not file_path(key).exists()
    assert Transaction.objects.for_user(user).filter(import_batch=batch).count() == 10
    assert set(Transaction.objects.for_user(user).values_list("source", flat=True)) == {"import"}


def test_xlsx_twin_gives_same_totals():
    client, user = make_client("x@example.com")
    batch = stage(client, user, "bank_statement.xlsx")
    tag_rows(batch, README_TAGS)
    client.post(confirm_url(batch))
    assert total(user, type="income") == Decimal("85620.00")
    assert total(user, type="expense") == Decimal("31400.50")


def test_untagged_commit_counts_transfer_and_sip_as_spending():
    client, user = make_client("u@example.com")
    batch = stage(client, user)
    client.post(confirm_url(batch))
    assert total(user, type="expense") == Decimal("46400.50")


def test_forced_failure_mid_commit_leaves_no_ledger_rows(monkeypatch, media):
    """Chunk size 3, the 2nd INSERT raises: the 1st chunk WAS written, then must vanish."""
    client, user = make_client()
    batch = stage(client, user)
    key = batch.storage_key
    monkeypatch.setattr(bank_commit, "CHUNK", 3)
    real = bank_commit._insert
    calls = {"n": 0, "written": 0}

    def flaky(chunk):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("forced failure on 2nd insert")
        out = real(chunk)
        calls["written"] += len(out)
        return out

    monkeypatch.setattr(bank_commit, "_insert", flaky)
    with pytest.raises(RuntimeError, match="forced failure"):
        confirm_batch(user, batch.pk)
    assert calls["written"] == 3  # rows really reached the database inside the transaction...
    assert Transaction.objects.for_user(user).count() == 0  # ...and were rolled back
    batch.refresh_from_db()
    assert batch.status == "previewed" and batch.committed_at is None
    assert batch.storage_key == key and file_path(key).exists()  # file kept for a retry


def test_failure_after_all_rows_written_still_rolls_back(monkeypatch):
    """Worst case: every ledger row is inserted, then saving the batch fails."""
    client, user = make_client("late@example.com")
    batch = stage(client, user)
    real_save = ImportBatch.save

    def boom(self, *a, **k):
        if k.get("update_fields") and "committed_at" in k["update_fields"]:
            assert Transaction.objects.for_user(user).count() == 10  # all written so far
            raise RuntimeError("forced failure at batch save")
        return real_save(self, *a, **k)

    monkeypatch.setattr(ImportBatch, "save", boom)
    with pytest.raises(RuntimeError, match="batch save"):
        confirm_batch(user, batch.pk)
    assert Transaction.objects.for_user(user).count() == 0
    assert ImportBatch.objects.for_user(user).get().status == "previewed"
    assert file_path(batch.storage_key).exists()


def test_failure_through_the_view_gives_500_and_no_rows(monkeypatch):
    client, user = make_client("v@example.com", raise_request_exception=False)
    batch = stage(client, user)

    def boom(_batch):
        raise RuntimeError("forced")

    monkeypatch.setattr(bank_commit, "on_commit", boom)
    assert client.post(confirm_url(batch)).status_code == 500
    assert Transaction.objects.for_user(user).count() == 0
    assert ImportBatch.objects.for_user(user).get().status == "previewed"


def test_bad_tag_in_staged_rows_rolls_back_everything():
    client, user = make_client("tag@example.com", raise_request_exception=False)
    batch = stage(client, user)
    tag_rows(batch, {3: "bogus"})
    assert client.post(confirm_url(batch)).status_code == 500
    assert Transaction.objects.for_user(user).count() == 0


def test_second_confirm_does_not_duplicate_rows():
    client, user = make_client("twice@example.com")
    batch = stage(client, user)
    client.post(confirm_url(batch))
    client.post(confirm_url(batch))
    assert Transaction.objects.for_user(user).count() == 10


def test_confirm_with_errors_needs_acknowledgement(media):
    client, user = make_client("err@example.com")
    batch = stage(client, user, "bank_bad_rows.csv")
    assert (batch.row_count, batch.error_count) == (3, 3)
    key = batch.storage_key

    client.post(confirm_url(batch))  # no acknowledgement
    assert Transaction.objects.for_user(user).count() == 0
    batch.refresh_from_db()
    assert batch.status == "previewed" and file_path(key).exists()

    r = client.post(confirm_url(batch), {"acknowledge_skip": "on"}, follow=True)
    assert Transaction.objects.for_user(user).count() == 3  # only the good rows
    assert "Skipped 3 rows" in r.content.decode()  # ROWS, via preview.skipped_rows
    assert not file_path(key).exists()


def test_cancel_writes_nothing_and_deletes_file():
    client, user = make_client("c@example.com")
    batch = stage(client, user)
    key = batch.storage_key
    client.post(reverse("imports:cancel", kwargs={"batch_id": batch.pk}))
    assert Transaction.objects.for_user(user).count() == 0 and not file_path(key).exists()


def test_other_users_batch_is_404_and_untouched():
    owner_client, owner = make_client("own@example.com")
    batch = stage(owner_client, owner)
    other_client, other = make_client("oth@example.com")
    assert other_client.post(confirm_url(batch)).status_code == 404
    assert Transaction.objects.for_user(owner).count() == 0
    assert ImportBatch.objects.for_user(owner).get().status == "previewed"


def test_confirm_is_post_only_and_needs_login():
    client, user = make_client("m@example.com")
    batch = stage(client, user)
    assert client.get(confirm_url(batch)).status_code == 405
    assert Client().post(confirm_url(batch)).status_code == 302
