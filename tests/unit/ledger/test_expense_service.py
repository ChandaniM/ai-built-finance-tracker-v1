"""T-029: expense model and service (add, edit, delete, list; per user; Decimal)."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import Http404

from apps.core.scoped import UnscopedQueryError
from apps.ledger import services as svc
from apps.ledger.models import Transaction

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"


@pytest.fixture
def asha():
    return User.objects.create_user("asha@example.com", PW)


@pytest.fixture
def ravi():
    return User.objects.create_user("ravi@example.com", PW)


def post(user, **over):
    cat = svc.ensure_default_categories(user)[0]
    data = {"date": "27/11/2026", "amount": "250", "category": str(cat.pk), "note": "Auto"}
    data.update(over)
    return data


def add(user, **over):
    cleaned = svc.validate_expense(user, post(user, **over))
    assert cleaned.ok, cleaned.errors
    return svc.add_expense(user, cleaned)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("250", "250.00"),
        ("1,25,000", "125000.00"),
        ("₹ 13,20,000.50", "1320000.50"),
        ("  85000 ", "85000.00"),
        ("0.01", "0.01"),
        ("Rs.1,899", "1899.00"),
    ],
)
def test_amount_parses_indian_commas_to_decimal(raw, expected):
    value, err = svc.parse_amount(raw)
    assert err is None
    assert isinstance(value, Decimal)
    assert value == Decimal(expected)


@pytest.mark.parametrize("raw", ["", None, "-5", "0", "0.00", "abc", "1e5", "12.345", "1.2.3"])
def test_bad_amounts_rejected(raw):
    value, err = svc.parse_amount(raw)
    assert value is None
    assert err


def test_amount_error_message_matches_prototype():
    assert svc.parse_amount("-5")[1] == "Amount must be a number above zero."


def test_amount_too_large():
    assert svc.parse_amount("9" * 13)[0] is None


def test_date_dd_mm_yyyy():
    assert svc.parse_date("27/11/2026") == (date(2026, 11, 27), None)
    assert svc.parse_date("1/2/2026")[0] == date(2026, 2, 1)
    for bad in ("2026-11-27", "31/02/2026", "", "27/13/2026", "x"):
        assert svc.parse_date(bad)[0] is None
        assert svc.parse_date(bad)[1]


def test_add_stores_manual_expense_with_decimal(asha):
    exp = add(asha, amount="250")
    exp.refresh_from_db()
    assert exp.amount == Decimal("250.00")
    assert (exp.type, exp.direction, exp.source) == ("expense", "out", "manual")
    assert exp.txn_date == date(2026, 11, 27)
    assert exp.note == "Auto"
    assert exp.user_id == asha.pk


def test_validation_collects_all_errors(asha):
    svc.ensure_default_categories(asha)
    cleaned = svc.validate_expense(asha, {"date": "x", "amount": "-5", "category": "", "note": ""})
    assert set(cleaned.errors) == {"date", "amount", "category"}
    assert not cleaned.ok


def test_note_length_limit(asha):
    cleaned = svc.validate_expense(asha, post(asha, note="x" * 201))
    assert "note" in cleaned.errors


def test_category_of_another_user_is_refused(asha, ravi):
    ravi_cat = svc.ensure_default_categories(ravi)[0]
    cleaned = svc.validate_expense(asha, post(asha, category=str(ravi_cat.pk)))
    assert "category" in cleaned.errors


def test_edit_changes_fields(asha):
    exp = add(asha)
    other = svc.ensure_default_categories(asha)[2]
    cleaned = svc.validate_expense(
        asha, post(asha, amount="1,899", note="Shoes", category=str(other.pk), date="19/11/2026")
    )
    svc.update_expense(exp, cleaned)
    exp.refresh_from_db()
    assert exp.amount == Decimal("1899.00")
    assert exp.note == "Shoes"
    assert exp.category == other
    assert exp.txn_date == date(2026, 11, 19)


def test_delete_removes_row(asha):
    exp = add(asha)
    svc.delete_expense(exp)
    assert Transaction.objects.for_user(asha).count() == 0


def test_list_is_per_month_newest_first_with_total(asha):
    add(asha, date="03/11/2026", amount="4,800")
    add(asha, date="27/11/2026", amount="640")
    add(asha, date="05/12/2026", amount="999")
    rows = list(svc.list_expenses(asha, 2026, 11))
    assert [r.amount for r in rows] == [Decimal("640.00"), Decimal("4800.00")]
    assert svc.month_total(asha, 2026, 11) == Decimal("5440.00")
    assert svc.month_total(asha, 2027, 1) == Decimal("0.00")


def test_isolation_between_users(asha, ravi):
    exp = add(asha)
    assert list(svc.list_expenses(ravi, 2026, 11)) == []
    assert svc.month_total(ravi, 2026, 11) == Decimal("0.00")
    with pytest.raises(Http404):
        svc.get_expense(ravi, exp.pk)
    assert svc.get_expense(asha, exp.pk) == exp


def test_bad_id_is_404(asha):
    with pytest.raises(Http404):
        svc.get_expense(asha, "not-a-uuid")


def test_imported_rows_are_not_editable_as_manual(asha):
    cat = svc.ensure_default_categories(asha)[0]
    row = Transaction.objects.create(
        user=asha, txn_date=date(2026, 11, 1), amount=Decimal("10"), category=cat, source="import"
    )
    with pytest.raises(Http404):
        svc.get_expense(asha, row.pk)


def test_database_refuses_non_positive_amount(asha):
    with pytest.raises(IntegrityError), transaction.atomic():
        Transaction.objects.create(user=asha, txn_date=date(2026, 11, 1), amount=Decimal("0"))


def test_unscoped_query_refused():
    with pytest.raises(UnscopedQueryError):
        Transaction.objects.all()
