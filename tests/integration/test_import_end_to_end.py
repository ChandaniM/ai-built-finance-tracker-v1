"""Sprint 4 integration: the whole bank import through the real views, no shortcuts between steps.

upload -> mapping page -> save mapping -> preview -> (acknowledge) -> confirm -> ledger.
Totals are compared with the hand calculation in tests/fixtures/README.md.

README spending (31,400.50) excludes the transfer (row 5) and the SIP (row 6). The test tags those
two rows through the preview's tag form (POST imports:preview_tags), as a user would. Without
tags spending is 46,400.50 (asserted too).
"""

from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Sum
from django.test import Client
from django.urls import reverse

from apps.imports import tags
from apps.imports.models import ImportBatch
from apps.imports.services import file_path
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
GUESS = {"col_0": "date", "col_1": "description", "col_2": "debit", "col_3": "credit", "col_4": "-"}


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def make_client(email):
    user = get_user_model().objects.create_user(email, PW)
    record_consent(user)
    client = Client()
    client.force_login(user)
    return client, user


def upload(client, name):
    data = (FIXTURES / name).read_bytes()
    return client.post(reverse("imports:index"), {"statement": SimpleUploadedFile(name, data)})


def total(user, **flt):
    qs = Transaction.objects.for_user(user).filter(**flt)
    return qs.aggregate(t=Sum("amount"))["t"] or Decimal("0.00")


def to_preview(client, user, name):
    """Upload and save the mapping; returns (batch, preview html)."""
    r = upload(client, name)
    batch = ImportBatch.objects.for_user(user).get(status=ImportBatch.PREVIEWED)
    assert r.status_code == 302 and r.url == reverse("imports:mapping", args=[batch.pk])
    page = client.get(r.url)
    assert page.status_code == 200 and "Match your columns" in page.content.decode()
    r = client.post(r.url, GUESS)
    assert r.status_code == 302 and r.url == reverse("imports:preview", args=[batch.pk])
    page = client.get(r.url)
    assert page.status_code == 200
    batch.refresh_from_db()
    return batch, page.content.decode()


def test_clean_statement_end_to_end_matches_readme_totals():
    client, user = make_client("e2e@example.com")
    batch, html = to_preview(client, user, "bank_statement.csv")
    assert batch.row_count == 10 and 'name="acknowledge_skip"' not in html  # nothing skipped
    assert Transaction.objects.for_user(user).count() == 0  # preview wrote nothing
    key = batch.storage_key
    assert file_path(key).exists()

    assert "₹46,400.50" in html and 'name="tag_5"' in html  # spending before tagging
    r = client.post(  # the real tag form: row 5 is a transfer, row 6 the SIP
        reverse("imports:preview_tags", args=[batch.pk]),
        {"tag_5": tags.TRANSFER, "tag_6": tags.INVESTMENT},
    )
    assert r.status_code == 302 and r.url == reverse("imports:preview", args=[batch.pk])
    assert "₹31,400.50" in client.get(r.url).content.decode()  # preview totals follow the tags

    r = client.post(reverse("imports:bank_confirm", args=[batch.pk]), follow=True)
    assert "Imported 10 rows." in r.content.decode()
    batch.refresh_from_db()
    assert batch.status == ImportBatch.COMMITTED and not file_path(key).exists()

    txns = Transaction.objects.for_user(user)
    assert txns.count() == 10 and all(t.import_batch_id == batch.pk for t in txns)
    earnings = total(user, type="income")
    spending = total(user, type="expense")
    assert (earnings, spending) == (Decimal("85620.00"), Decimal("31400.50"))
    assert earnings - spending == Decimal("54219.50")
    assert total(user, type="transfer") == Decimal("10000.00")
    assert total(user, type="investment") == Decimal("5000.00")
    # Decision S4: imported spending is categorised "Other"; credits and tagged rows are not.
    assert all(t.category.name == "Other" for t in txns.filter(type="expense"))
    assert not txns.exclude(type="expense").filter(category__isnull=False).exists()


def test_untagged_statement_counts_every_debit_as_spending():
    client, user = make_client("untagged@example.com")
    batch, _ = to_preview(client, user, "bank_statement.csv")
    client.post(reverse("imports:bank_confirm", args=[batch.pk]))
    assert total(user, type="expense") == Decimal("46400.50")
    assert total(user, type="income") == Decimal("85620.00")


def test_bad_rows_file_needs_acknowledgement_then_imports_only_good_rows():
    client, user = make_client("bad@example.com")
    batch, html = to_preview(client, user, "bank_bad_rows.csv")
    assert batch.row_count == 3
    assert 'name="acknowledge_skip"' in html and "Import 3 rows, skip 3" in html
    confirm = reverse("imports:bank_confirm", args=[batch.pk])
    key = batch.storage_key

    # Skip without ticking: refused, back on the preview, nothing written, file kept.
    r = client.post(confirm)
    assert r.status_code == 302 and r.url == reverse("imports:preview", args=[batch.pk])
    batch.refresh_from_db()
    assert batch.status == ImportBatch.PREVIEWED and file_path(key).exists()
    assert Transaction.objects.for_user(user).count() == 0

    # The old Sprint 3 route must not bypass the rule either.
    client.post(reverse("imports:confirm", args=[batch.pk]))
    batch.refresh_from_db()
    assert batch.status == ImportBatch.PREVIEWED
    assert Transaction.objects.for_user(user).count() == 0

    # Acknowledged: the 3 good rows land; message counts ROWS.
    r = client.post(confirm, {"acknowledge_skip": "on"}, follow=True)
    assert "Imported 3 rows. Skipped 3 rows." in r.content.decode()
    batch.refresh_from_db()
    assert batch.status == ImportBatch.COMMITTED and not file_path(key).exists()
    assert Transaction.objects.for_user(user).count() == 3


def test_old_confirm_route_acknowledged_also_works():
    client, user = make_client("old@example.com")
    batch, _ = to_preview(client, user, "bank_bad_rows.csv")
    client.post(reverse("imports:confirm", args=[batch.pk]), {"acknowledge_skip": "on"})
    assert Transaction.objects.for_user(user).count() == 3


def test_unknown_columns_file_reaches_mapping_and_can_be_mapped():
    client, user = make_client("unk@example.com")
    r = upload(client, "bank_unknown_columns.csv")
    batch = ImportBatch.objects.for_user(user).get()
    assert r.status_code == 302 and r.url == reverse("imports:mapping", args=[batch.pk])
    assert batch.row_count == 0
    html = client.get(r.url).content.decode()
    assert "Foo" in html and "Qux" in html
    chosen = {"col_0": "date", "col_1": "description", "col_2": "debit", "col_3": "credit"}
    r = client.post(r.url, chosen)
    assert r.status_code == 302 and r.url == reverse("imports:preview", args=[batch.pk])
    # The cells are not dates or amounts, so every row is a problem and none is importable.
    batch.refresh_from_db()
    assert batch.row_count == 0
    client.post(reverse("imports:bank_confirm", args=[batch.pk]), {"acknowledge_skip": "on"})
    assert Transaction.objects.for_user(user).count() == 0
