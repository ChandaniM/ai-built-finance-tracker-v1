"""T-045: investment P/L (FR-15, US-4), hand-calculated.

US-4: invested 10,000 -> 11,500 = +1,500.00, +15.00%; invested 10,000 -> 9,000 = -1,000.00, -10.00%.
SIP fixture total: 40,000 -> 42,500 = +2,500.00, 2,500/40,000 = 6.25%.
Stock fixture total: 19,641.50 -> 19,251.75 = -389.75, 389.75/19,641.50 = 1.9843% -> -1.98%.
FAKEC: 460.25 / 8,641.50 = 5.3260% -> 5.33%.
"""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.core.scoped import UnscopedQueryError
from apps.investments import services
from apps.investments.models import Holding
from apps.privacy import deletion

User = get_user_model()
D = Decimal


def test_us4_profit_case():
    r = services.profit_loss(D("10000"), D("11500"))
    assert (r.pl, r.pct, r.direction) == (D("1500.00"), D("15.00"), "Profit")


def test_us4_loss_case():
    r = services.profit_loss(D("10000.00"), D("9000.00"))
    assert (r.pl, r.pct, r.direction) == (D("-1000.00"), D("-10.00"), "Loss")


def test_zero_invested_guard_no_division():
    r = services.profit_loss(D("0.00"), D("250.00"))
    assert r.pl == D("250.00") and r.pct is None


def test_zero_invested_and_zero_current():
    r = services.profit_loss(D("0"), D("0"))
    assert (r.pl, r.pct, r.direction) == (D("0.00"), None, "No change")


def test_rounding_half_up_two_places():
    assert services.profit_loss(D("8641.50"), D("9101.75")).pct == D("5.33")
    assert services.profit_loss(D("19641.50"), D("19251.75")).pct == D("-1.98")
    assert services.profit_loss(D("40000"), D("42500")).pct == D("6.25")
    assert services.profit_loss(D("8"), D("8.01")).pct == D("0.13")  # 0.125 rounds up


@pytest.fixture
def asha(db):
    return User.objects.create_user("asha@example.com", "correct horse battery staple")


def add(user, kind, name, invested, current):
    return Holding.objects.create(
        user=user,
        asset_type=kind,
        name_or_symbol=name,
        units_or_qty=D("1"),
        invested_amount=D(invested),
        current_value=D(current),
        as_of_date=date(2026, 12, 1),
    )


def test_total_over_sip_fixture(asha):
    add(asha, "mutual_fund", "A", "10000.00", "11500.00")
    add(asha, "mutual_fund", "B", "10000.00", "9000.00")
    add(asha, "mutual_fund", "C", "20000.00", "22000.00")
    t = services.total_pl(asha)
    assert (t.invested, t.current, t.pl, t.pct) == (
        D("40000.00"),
        D("42500.00"),
        D("2500.00"),
        D("6.25"),
    )
    per = {h.name_or_symbol: p for h, p in services.holdings_with_pl(asha)}
    assert (per["A"].pl, per["A"].pct) == (D("1500.00"), D("15.00"))
    assert (per["B"].pl, per["B"].pct) == (D("-1000.00"), D("-10.00"))
    assert (per["C"].pl, per["C"].pct) == (D("2000.00"), D("10.00"))


def test_total_with_no_holdings_is_zero_not_a_division(asha):
    t = services.total_pl(asha)
    assert (t.invested, t.current, t.pl, t.pct) == (D("0.00"), D("0.00"), D("0.00"), None)
    assert services.holdings_with_pl(asha) == []


def test_totals_are_per_user(asha):
    other = User.objects.create_user("ravi@example.com", "correct horse battery staple")
    add(asha, "stock", "FAKEA", "1000.00", "1150.00")
    add(other, "stock", "FAKEB", "5.00", "1.00")
    assert services.total_pl(asha).current == D("1150.00")
    assert services.total_pl(other).current == D("1.00")


def snap(user, when, invested, current, name="A"):
    return services.upsert_holding(
        user,
        as_of_date=when,
        asset_type="mutual_fund",
        name_or_symbol=name,
        units_or_qty=D("1"),
        invested_amount=D(invested),
        current_value=D(current),
    )


def test_reimport_later_date_replaces_and_totals_use_current_row(asha):
    assert snap(asha, date(2026, 11, 1), "10000", "11500") == "created"
    assert snap(asha, date(2026, 12, 1), "10000", "9000") == "replaced"
    assert Holding.objects.for_user(asha).count() == 1
    t = services.total_pl(asha)
    assert (t.current, t.pl, t.pct) == (D("9000.00"), D("-1000.00"), D("-10.00"))
    assert len(services.holdings_with_pl(asha)) == 1


def test_older_import_does_not_overwrite_newer(asha):
    snap(asha, date(2026, 12, 1), "10000", "9000")
    assert snap(asha, date(2026, 11, 1), "10000", "11500") == "skipped"
    h = Holding.objects.for_user(asha).get()
    assert (h.current_value, h.as_of_date) == (D("9000.00"), date(2026, 12, 1))


def test_same_name_for_other_user_or_type_is_separate(asha):
    other = User.objects.create_user("ravi@example.com", "correct horse battery staple")
    snap(asha, date(2026, 12, 1), "1", "2")
    snap(other, date(2026, 12, 1), "1", "2")
    add(asha, "stock", "A", "1", "2")
    assert Holding.objects.for_user(asha).count() == 2


def test_unscoped_query_refused(asha):
    with pytest.raises(UnscopedQueryError):
        Holding.objects.all()


def test_holding_is_registered_for_delete_all():
    assert "investments.Holding" in {t.label for t in deletion.targets()}
