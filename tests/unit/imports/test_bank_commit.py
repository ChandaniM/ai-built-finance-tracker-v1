"""T-039 bank commit rules: income, spending, transfer/investment tags, masking, hash."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.imports import bank_commit, masking, tags
from apps.imports.models import ImportBatch
from apps.ledger.models import Category, Transaction

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user("bc@example.com", "correct horse battery staple")


def make_batch(user, rows):
    return ImportBatch.objects.create(
        user=user, kind=ImportBatch.BANK, source_format="csv", file_sha256="0" * 64, rows=rows
    )


def row(n, direction, amount, desc="X", tag=None, date="2026-10-01"):
    r = {"row": n, "date": date, "description": desc, "direction": direction, "amount": amount}
    if tag is not None:
        r["tag"] = tag
    return r


def only(user):
    return list(Transaction.objects.for_user(user).order_by("created_at"))


def test_credit_is_income_debit_is_expense(user):
    batch = make_batch(user, [row(1, "in", "10.50"), row(2, "out", "4.25")])
    bank_commit.on_commit(batch)
    a, b = only(user)
    assert (a.type, a.direction, a.amount, a.source) == ("income", "in", Decimal("10.50"), "import")
    assert (b.type, b.direction, b.amount) == ("expense", "out", Decimal("4.25"))
    assert a.import_batch_id == batch.pk and a.user_id == user.pk


def test_refund_and_interest_credits_count_as_income(user):
    batch = make_batch(
        user,
        [row(1, "in", "500.00", "REFUND MADEUP SHOP"), row(2, "in", "120.00", "SAVINGS INTEREST")],
    )
    bank_commit.on_commit(batch)
    assert {t.type for t in only(user)} == {"income"}


def test_tags_override_type(user):
    batch = make_batch(
        user,
        [row(1, "out", "100.00", tag=tags.TRANSFER), row(2, "out", "50.00", tag=tags.INVESTMENT)],
    )
    bank_commit.on_commit(batch)
    assert [t.type for t in only(user)] == ["transfer", "investment"]


def test_unknown_tag_aborts_before_any_insert(user):
    batch = make_batch(user, [row(1, "in", "1.00"), row(2, "out", "2.00", tag="bogus")])
    with pytest.raises(tags.BadTag):
        bank_commit.on_commit(batch)
    assert only(user) == []


def test_only_last_four_digits_of_long_numbers_are_kept(user):
    batch = make_batch(user, [row(1, "out", "1.00", "NEFT TO 123456789012 ACME REF 7788")])
    bank_commit.on_commit(batch)
    (t,) = only(user)
    assert "123456789012" not in t.note and "XXXXXXXX9012" in t.note and "7788" in t.note
    assert t.account_last4 == ""  # no account column is parsed; nothing is guessed


def test_there_is_one_masking_function():
    assert not hasattr(bank_commit, "mask_digits")  # B's duplicate was removed (CEO, S4)
    assert bank_commit.mask_account_numbers is masking.mask_account_numbers
    assert masking.mask_account_numbers("A/C 1234567890") == "A/C XXXXXX7890"
    assert masking.mask_account_numbers("XXXXXX1234 and 99") == "XXXXXX1234 and 99"


def test_debits_get_other_category_credits_and_tagged_rows_get_none(user):
    batch = make_batch(
        user,
        [
            row(1, "out", "4.00"),
            row(2, "in", "9.00"),
            row(3, "out", "5.00", tag=tags.TRANSFER),
            row(4, "out", "6.00", tag=tags.INVESTMENT),
        ],
    )
    bank_commit.on_commit(batch)
    out, inc, transfer, invest = only(user)
    assert out.category is not None and out.category.name == "Other"
    assert inc.category is None and transfer.category is None and invest.category is None
    assert Category.objects.for_user(user).filter(name="Other").count() == 1


def test_identical_rows_get_distinct_hashes_and_stable_values(user):
    rows = [row(1, "out", "5.00", "TEA"), row(2, "out", "5.00", "TEA")]
    bank_commit.on_commit(make_batch(user, rows))
    h1, h2 = (t.dedupe_hash for t in only(user))
    assert h1 != h2 and len(h1) == 64
    assert bank_commit.build_rows(make_batch(user, rows))[0].dedupe_hash == h1


def test_non_bank_batch_writes_no_ledger_rows(user):
    """T-044: SIP and stock batches go to the holdings commit; the ledger is never touched.
    A bank-shaped row has no holding fields, so the holdings commit refuses it."""
    batch = make_batch(user, [row(1, "in", "1.00")])
    batch.kind = ImportBatch.SIP
    with pytest.raises(ValueError):
        bank_commit.on_commit(batch)
    assert only(user) == []


def test_chunks_all_inserted(user, monkeypatch):
    monkeypatch.setattr(bank_commit, "CHUNK", 3)
    bank_commit.on_commit(make_batch(user, [row(i, "out", "1.00") for i in range(1, 11)]))
    assert len(only(user)) == 10
