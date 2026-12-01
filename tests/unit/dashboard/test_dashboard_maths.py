"""T-047, T-049, T-054: dashboard maths with hand-calculated fixtures (US-4, R-4).

Nov 2026 (hand calculation):
  income   85,000.00 + 1,250.50 (bank interest)            = 86,250.50
  expense  12,000.25 + 3,499.75 + 800.00                    = 16,300.00
  investment 10,000 and transfer 5,000 are EXCLUDED
  net savings = 86,250.50 - 16,300.00                       = 69,950.50
  kept        = 69,950.50 / 86,250.50 = 81.1016...%         -> 81.1
Oct 2026 (deficit): income 20,000.00, expense 26,500.50 -> net -6,500.50, kept -32.5025% -> -32.5
"""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.dashboard import services
from apps.ledger.models import Transaction

User = get_user_model()
pytestmark = pytest.mark.django_db
D = Decimal


def add(user, when, amount, kind):
    return Transaction.objects.create(
        user=user,
        txn_date=when,
        amount=D(amount),
        type=kind,
        direction="in" if kind == "income" else "out",
    )


@pytest.fixture
def asha():
    return User.objects.create_user("asha@example.com", "correct horse battery staple")


@pytest.fixture
def ravi():
    return User.objects.create_user("ravi@example.com", "correct horse battery staple")


@pytest.fixture
def books(asha):
    add(asha, date(2026, 11, 1), "85000.00", "income")
    add(asha, date(2026, 11, 30), "1250.50", "income")  # last day of month counts
    add(asha, date(2026, 11, 5), "12000.25", "expense")
    add(asha, date(2026, 11, 6), "3499.75", "expense")
    add(asha, date(2026, 11, 7), "800.00", "expense")
    add(asha, date(2026, 11, 8), "10000.00", "investment")  # excluded
    add(asha, date(2026, 11, 9), "5000.00", "transfer")  # excluded
    add(asha, date(2026, 12, 1), "999.00", "expense")  # next month: not in Nov
    add(asha, date(2026, 10, 31), "999.00", "expense")  # previous month: not in Nov
    add(asha, date(2026, 10, 1), "20000.00", "income")
    add(asha, date(2026, 10, 2), "26500.50", "expense")
    return asha


def test_november_hand_calculation(books):
    t = services.totals_for_month(books, 2026, 11)
    assert t.earnings == D("86250.50")
    assert t.spending == D("16300.00")
    assert t.net_savings == D("69950.50")
    assert t.kept_percent == D("81.1")
    assert not t.is_deficit
    assert t.shortfall == D("0")
    assert t.count == 5


def test_investment_and_transfer_never_counted(asha):
    add(asha, date(2026, 11, 8), "10000.00", "investment")
    add(asha, date(2026, 11, 9), "5000.00", "transfer")
    t = services.totals_for_month(asha, 2026, 11)
    assert (t.earnings, t.spending, t.net_savings, t.count) == (D("0"), D("0"), D("0"), 0)
    assert services.has_any_data(asha) is False


def test_deficit_month_is_negative(books):
    # October: 20,000.00 - (26,500.50 + 999.00 on 31 Oct) = -7,499.50
    t = services.totals_for_month(books, 2026, 10)
    assert t.earnings == D("20000.00")
    assert t.spending == D("27499.50")
    assert t.net_savings == D("-7499.50")
    assert t.is_deficit
    assert t.shortfall == D("7499.50")
    assert t.kept_percent == D("-37.5")  # -7499.50 / 20000 = -37.4975 -> -37.5


def test_spending_without_earnings_has_no_percent(asha):
    add(asha, date(2026, 11, 3), "250.00", "expense")
    t = services.totals_for_month(asha, 2026, 11)
    assert t.net_savings == D("-250.00")
    assert t.kept_percent is None  # no divide by zero


def test_december_boundaries_and_year_rollover(books):
    assert services.month_bounds(2026, 12) == (date(2026, 12, 1), date(2027, 1, 1))
    assert services.shift_month(2026, 1, -1) == (2025, 12)
    assert services.shift_month(2026, 12, 1) == (2027, 1)
    dec = services.totals_for_month(books, 2026, 12)
    assert dec.spending == D("999.00")


def test_decimal_precision_no_float_drift(asha):
    for _ in range(10):
        add(asha, date(2026, 11, 2), "0.10", "expense")
    assert services.totals_for_month(asha, 2026, 11).spending == D("1.00")


def test_trend_six_months_oldest_first_with_gaps(books):
    rows = services.trend(books, 2026, 11)
    assert [r.key for r in rows] == [
        "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11",
    ]  # fmt: skip
    assert [r.totals.count for r in rows[:4]] == [0, 0, 0, 0]  # gaps kept, no fake zeros
    assert rows[4].totals.net_savings == D("-7499.50")
    assert rows[5].totals.net_savings == D("69950.50")


def test_other_users_rows_never_included(books, ravi):
    add(ravi, date(2026, 11, 2), "1000000.00", "income")
    assert services.totals_for_month(books, 2026, 11).earnings == D("86250.50")
    assert services.totals_for_month(ravi, 2026, 11).spending == D("0")


def test_parse_month_defaults_and_rejects_bad_input():
    today = date(2026, 12, 1)
    assert services.parse_month(None, today) == (2026, 12)
    assert services.parse_month("2026-10", today) == (2026, 10)
    assert services.parse_month("2027-01", today) == (2026, 12)  # future: current month
    assert services.parse_month("garbage", today) == (2026, 12)
    assert services.parse_month("2026-13", today) == (2026, 12)
