"""T-048, T-111, T-051, T-114, T-112, T-113: investments on the dashboard, hand-calculated P/L."""

import re
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.dashboard.templatetags.pl import inr2, signed_inr, signed_pct
from apps.investments.models import Holding
from apps.ledger.models import Transaction
from apps.profiles.models import Profile, record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
pytestmark = pytest.mark.django_db


@pytest.fixture
def user(client):
    u = User.objects.create_user("asha@example.com", "correct horse battery staple")
    record_consent(u)
    p = complete_onboarding(u)
    p.onboarding_step = Profile.STEP2_DONE
    p.save()
    client.force_login(u)
    return u


def hold(user, name, invested, current, when=date(2026, 11, 28), kind="mutual_fund"):
    return Holding.objects.create(
        user=user, asset_type=kind, name_or_symbol=name, units_or_qty=Decimal("1"),
        invested_amount=Decimal(invested), current_value=Decimal(current), as_of_date=when,
    )  # fmt: skip


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


# ---- T-113: hand-calculated P/L cases through the page ----


def test_us4_profit_case_plus_1500_and_15_percent(client, user):
    hold(user, "Alpha Fund", "10000", "11500")
    t = text(client.get("/dashboard/").content.decode())
    assert "▲ Profit +₹1,500.00" in t  # 11,500 - 10,000
    assert "Gain" not in t and "gain / loss" not in t.lower()  # Owner wording: Profit/Loss only
    assert "+15.00%" in t  # 1,500 / 10,000


def test_us4_loss_case_minus_1000_and_10_percent_with_word_and_glyph(client, user):
    hold(user, "Beta Fund", "10000", "9000")
    t = text(client.get("/dashboard/").content.decode())
    assert "▼ Loss -₹1,000.00" in t  # glyph and word, not colour alone
    assert "-10.00%" in t
    assert "▲" not in t.split("Investments", 1)[1].split("Last 6 months")[0]


def test_zero_invested_shows_na_not_a_division(client, user):
    hold(user, "Free Units", "0", "500")
    t = text(client.get("/dashboard/").content.decode())
    assert "n/a" in t
    assert "▲ Profit +₹500.00" in t


def test_no_change_is_worded(client, user):
    hold(user, "Flat Fund", "2000", "2000")
    t = text(client.get("/investments/").content.decode())
    assert "No change" in t and "+0.00%" not in t and "0.00%" in t


def test_filters_by_hand():
    assert signed_inr(Decimal("58164")) == "+₹58,164.00"
    assert signed_inr(Decimal("-5390")) == "-₹5,390.00"
    assert signed_inr(Decimal("0")) == "₹0.00"
    assert inr2(Decimal("105000")) == "₹1,05,000.00"  # S5-4: always 2 decimals
    assert inr2(Decimal("1234567.89")) == "₹12,34,567.89"
    assert signed_pct(Decimal("9.22")) == "+9.22%"
    assert signed_pct(Decimal("-8.98")) == "-8.98%"
    assert signed_pct(None) == "n/a"


# ---- T-048 / T-111: totals, separate from net savings ----


def test_totals_are_sums_of_latest_snapshots_with_indian_grouping(client, user):
    hold(user, "A", "120000", "146820")
    hold(user, "B", "90000", "98430")
    hold(user, "TCS", "42240", "39720", kind="stock")
    t = text(client.get("/dashboard/").content.decode())
    assert "₹2,52,240.00" in t  # invested 120000 + 90000 + 42240
    assert "₹2,84,970.00" in t  # value 146820 + 98430 + 39720
    assert "+₹32,730.00" in t  # 284970 - 252240


def test_reimport_replaces_snapshot_not_double_counted(client, user):
    from apps.investments.services import total_pl

    hold(user, "A", "1000", "1100", when=date(2026, 10, 1))
    with pytest.raises(IntegrityError), transaction.atomic():
        hold(user, "A", "1000", "1200", when=date(2026, 11, 1))  # DB refuses a 2nd row
    assert total_pl(user).invested == Decimal("1000.00")  # one row per holding


def test_net_savings_never_combined_with_investment_pl(client, user):
    today = date.today()
    for amt, kind in (("85000", "income"), ("57960", "expense")):
        Transaction.objects.create(
            user=user, txn_date=today, amount=Decimal(amt), type=kind,
            direction="in" if kind == "income" else "out",
        )  # fmt: skip
    hold(user, "A", "10000", "11500")
    html = client.get("/dashboard/").content.decode()
    hero = re.search(r'<p class="dash-hero__fig">(.*?)</p>', html).group(1)
    assert hero == "₹27,040.00"  # 85,000 - 57,960, no investment P/L added
    assert "₹28,540" not in html  # 27,040 + 1,500 must never appear


def test_all_time_toggle_scopes_holdings_by_month(client, user):
    Transaction.objects.create(
        user=user, txn_date=date(2026, 11, 3), amount=Decimal("100"), type="income", direction="in"
    )
    hold(user, "Nov Fund", "10000", "11500", when=date(2026, 11, 28))
    hold(user, "Oct Fund", "5000", "4000", when=date(2026, 10, 5))
    all_t = text(client.get("/dashboard/?month=2026-11&scope=all").content.decode())
    assert "Oct Fund" in all_t and "Nov Fund" in all_t
    month_t = text(client.get("/dashboard/?month=2026-11&scope=month").content.decode())
    assert "Nov Fund" in month_t and "Oct Fund" not in month_t
    assert "Holdings dated in November 2026" in month_t
    # The KPI cards stay all-time: invested 15,000 in both views.
    assert "Total invested ₹15,000.00" in month_t
    none_t = text(client.get("/dashboard/?month=2026-09&scope=month").content.decode())
    assert "No holdings are dated in September 2026" in none_t


# ---- T-114 / T-051: holdings table, dates ----


def test_holdings_table_row_per_holding_with_dd_mm_yyyy(client, user):
    hold(user, "Alpha Fund", "10000", "11500", when=date(2026, 11, 28))
    hold(user, "Beta Fund", "10000", "9000", when=date(2026, 1, 5))
    html = client.get("/dashboard/").content.decode()
    rows = re.search(r"<tbody>(.*?)</tbody>", html, re.S).group(1)
    assert rows.count('<th scope="row" class="nm">') == 2  # tfoot has its own Total row header
    assert "28/11/2026" in html and "05/01/2026" in html
    assert "2026-11-28" not in html
    assert "<caption" in html and 'scope="col"' in html


def test_investments_sidebar_page_groups_sips_and_stocks(client, user):
    hold(user, "Alpha Fund", "10000", "11500")
    hold(user, "TCS", "42240", "39720", kind="stock")
    html = client.get("/investments/").content.decode()
    t = text(html)
    assert "<h1>Investments</h1>" in html and "arrives in a later update" not in html
    assert "SIPs and mutual funds" in t and "Stocks" in t
    assert "▼ Loss -₹2,520" in t and "-5.97%" in t  # 39720-42240 = -2520; /42240 = -5.966%
    assert "latest file dated 28/11/2026" in t


def test_holdings_are_per_user(client, user):
    other = User.objects.create_user("other@example.com", "correct horse battery staple")
    hold(other, "Secret Fund", "1", "2")
    assert "Secret Fund" not in client.get("/investments/").content.decode()


# ---- T-112: empty states ----


def test_no_holdings_shows_guidance_and_no_zero_facts(client, user):
    Transaction.objects.create(
        user=user, txn_date=date.today(), amount=Decimal("100"), type="income", direction="in"
    )
    html = client.get("/dashboard/").content.decode()
    t = text(html)
    assert "No investments yet" in t and "Import a SIP or stock file" in t
    assert "Total invested" not in t and "Profit / loss" not in t
    pattern = r'<section class="card" aria-labelledby="ivc-h">.*?</section>'
    card = re.search(pattern, html, re.S).group(0)
    assert "₹" not in card and "%" not in card  # no investment zeros shown as facts


def test_investments_page_empty_has_guidance_and_no_figures(client, user):
    html = client.get("/investments/").content.decode()
    t = text(html)
    assert "No investments yet" in t and "Import a SIP file" in t and "Import a stock file" in t
    assert "₹" not in t and "%" not in t


def test_holdings_only_user_sees_investments_not_the_empty_state(client, user):
    hold(user, "Alpha Fund", "10000", "11500")
    t = text(client.get("/dashboard/").content.decode())
    assert "Nothing to show yet" not in t
    assert "Alpha Fund" in t and "You have not added a bank statement" in t


def test_fully_empty_dashboard_mentions_sip_and_stock_import(client, user):
    t = text(client.get("/dashboard/").content.decode())
    assert "Nothing to show yet" in t and "SIP or stock file" in t and "₹" not in t
