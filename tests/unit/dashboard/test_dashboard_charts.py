"""T-103 category donut, T-107 trend charts, T-102 click-through (hand-calculated fixtures).

Nov 2026 (hand calculation):
  income    85,000.00 + 1,250.50                    = 86,250.50
  expense   Food 12,000.25 + 3,999.75               = 16,000.00   (40.0 %)
            Housing 20,000.00                        = 20,000.00   (50.0 %)
            no category 4,000.00                     =  4,000.00   (10.0 %)
            spending                                 = 40,000.00
  net savings 86,250.50 - 40,000.00                  = 46,250.50
  excluded: transfer 9,999.00 and investment 5,555.00 (never earnings or spending)
Oct 2026: income 50,000.00, expense 52,000.50 -> net -2,000.50 (deficit)
"""

import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.dashboard import charts, services
from apps.ledger.models import Category, Transaction
from apps.profiles.models import Profile, record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
pytestmark = pytest.mark.django_db
D = Decimal


def add(user, when, amount, kind, cat=None, note=""):
    return Transaction.objects.create(
        user=user, txn_date=when, amount=D(amount), type=kind, category=cat, note=note,
        direction="in" if kind == "income" else "out",
    )  # fmt: skip


@pytest.fixture
def books(client):
    user = User.objects.create_user("asha@example.com", "correct horse battery staple")
    record_consent(user)
    profile = complete_onboarding(user)
    profile.onboarding_step = Profile.STEP2_DONE
    profile.save()
    client.force_login(user)
    food = Category.objects.create(user=user, name="Food")
    housing = Category.objects.create(user=user, name="Housing")
    add(user, "2026-11-01", "85000.00", "income", note="Salary")
    add(user, "2026-11-30", "1250.50", "income", note="Interest")
    add(user, "2026-11-03", "12000.25", "expense", food, "Groceries")
    add(user, "2026-11-20", "3999.75", "expense", food, "Dinner")
    add(user, "2026-11-05", "20000.00", "expense", housing, "Rent")
    add(user, "2026-11-12", "4000.00", "expense", None, "Cash")
    add(user, "2026-11-08", "9999.00", "transfer")
    add(user, "2026-11-09", "5555.00", "investment")
    add(user, "2026-10-02", "50000.00", "income")
    add(user, "2026-10-15", "52000.50", "expense", food)
    other = User.objects.create_user("bo@example.com", "correct horse battery staple")
    add(other, "2026-11-04", "777.00", "expense", Category.objects.create(user=other, name="Food"))
    user.food, user.housing = food, housing
    return user


def page(client, extra=""):
    return client.get(f"/dashboard/?month=2026-11{extra}").content.decode()


def rows_url(**params):
    from urllib.parse import urlencode

    return reverse("dashboard:rows") + "?" + urlencode(params)


# ---- T-103 ----


def test_breakdown_hand_calculated(books):
    got = [(s.name, s.amount, s.percent) for s in services.category_breakdown(books, 2026, 11)]
    assert got == [
        ("Housing", D("20000.00"), D("50.0")),
        ("Food", D("16000.00"), D("40.0")),
        ("Uncategorised", D("4000.00"), D("10.0")),
    ]
    assert sum(s.amount for s in services.category_breakdown(books, 2026, 11)) == D("40000.00")


def test_recategorised_import_moves_between_slices(books):
    row = Transaction.objects.for_user(books).get(note="Cash")
    row.category, row.source = books.housing, "import"
    row.save()
    got = {s.name: s.amount for s in services.category_breakdown(books, 2026, 11)}
    assert got == {"Housing": D("24000.00"), "Food": D("16000.00")}


def test_donut_and_table_carry_the_data(client, books):
    html = page(client)
    assert 'class="donut"' in html and 'role="img"' in html
    assert "<table" in html and "Spending by category in November 2026" in html
    for text in ("Housing", "Food", "Uncategorised", "₹20,000.00", "₹16,000.00", "50.0%", "10.0%"):
        assert text in html
    # not colour-only: every legend row carries its number and name in text
    assert re.search(r'swatch--1" aria-hidden="true">1</i><span>Housing', html)
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)  # no inline script (CSP)


def test_donut_offsets_follow_percent(books):
    geo = charts.donut(services.category_breakdown(books, 2026, 11))
    assert [g["offset"] for g in geo] == [25.0, -25.0, -65.0]  # 25 - 0, 25 - 50, 25 - 90
    assert [g["dash"] for g in geo] == [49.2, 39.2, 9.2]  # share minus the 0.8 gap


def test_no_donut_without_spending(client, books):
    Transaction.objects.for_user(books).filter(type="expense").delete()
    assert "Where it went" not in page(client)


# ---- T-107 ----


def test_compact_labels():
    got = [charts.compact(D(v)) for v in ("999", "1500", "100000", "250000", "15000000")]
    assert got == ["999", "1.5k", "1L", "2.5L", "1.5Cr"]


def test_trend_chart_and_table_six_and_twelve_months(client, books):
    html = page(client)
    assert 'id="tr-es"' in html and 'id="tr-net"' in html
    assert html.count('<th scope="row"><a class="lnk" href="?month=') == 6
    assert "Last 6 months" in html
    html12 = page(client, "&range=12")
    assert html12.count('<th scope="row"><a class="lnk" href="?month=') == 12
    assert "Last 12 months" in html12


def test_deficit_month_is_not_colour_only(client, books):
    html = page(client)
    assert "overspent" in html  # word in the table (Oct deficit)
    assert "&#9660;" in html or "▼" in html  # glyph
    assert 'fill="url(#hatch-net)"' in html  # hatched bar
    assert "&#9660; -2k<" in html  # signed value label under the zero line
    nets = [b for b in charts.net_chart(services.trend(books, 2026, 11))["bars"] if b["has"]]
    oct_bar, nov_bar = nets
    zero = charts.net_chart(services.trend(books, 2026, 11))["zero"]
    assert oct_bar["deficit"] and oct_bar["y"] >= zero  # deficit hangs below the zero line
    assert not nov_bar["deficit"] and nov_bar["label"] == "46.3k"


def test_phone_variant_charts_and_stacked_tables(client, books):
    """B-1..B-3: a separate narrow viewBox (so 12 px text stays 12 px on a phone), stacked tables,
    and no table inside a scroll box."""
    html = page(client)
    for sfx, width in (("-xs", 240), ("-s", 360), ("-m", 520), ("", 720)):
        assert f'id="tr-es{sfx}"' in html and f'id="tr-net{sfx}"' in html
        assert f'viewBox="0 0 {width} 280"' in html
        assert f"hatch-net{sfx}" in html  # unique pattern ids per variant
    assert "table--stack" in html.split('id="trend-h"')[1]
    assert "table-wrap" not in html.split('id="cat-h"')[1].split('id="ivc-h"')[0]
    assert 'data-label="Net savings"' in html and 'data-label="Result"' in html
    rows = rows_page(client, kind="spending", month="2026-11")
    assert "table--stack" in rows and 'data-label="Amount"' in rows and "table-wrap" not in rows
    assert 'title="Groceries"' in rows


def test_phone_chart_labels_thin_out_for_twelve_months(books):
    months = services.trend(books, 2026, 11, 12)
    bars = charts.net_chart(months, 240)["bars"]
    assert sum(b["show_mo"] for b in bars) == 6 and not any(b["show_val"] for b in bars)
    wide = charts.net_chart(months)["bars"]
    assert all(b["show_mo"] for b in wide)


def test_trend_table_amounts(client, books):
    html = page(client)
    assert "₹86,250.50" in html and "₹40,000.00" in html and "₹46,250.50" in html
    assert "-₹2,000.50" in html  # Oct net


# ---- T-102 ----


def rows_page(client, **params):
    resp = client.get(rows_url(**params))
    assert resp.status_code == 200
    return resp.content.decode()


def test_earnings_click_through_total_equals_figure(client, books):
    html = rows_page(client, kind="earnings", month="2026-11")
    assert "Salary" in html and "Interest" in html and "Rent" not in html
    assert "Total of 2 rows" in html and "₹86,250.50" in html


def test_spending_click_through_excludes_transfers_and_investments(client, books):
    html = rows_page(client, kind="spending", month="2026-11")
    assert "Total of 4 rows" in html and "₹40,000.00" in html
    assert "9,999" not in html and "5,555" not in html and "777.00" not in html


def test_category_click_through(client, books):
    html = rows_page(client, kind="spending", month="2026-11", cat=str(books.food.pk))
    assert "Groceries" in html and "Dinner" in html and "Rent" not in html
    assert "Total of 2 rows" in html and "₹16,000.00" in html
    none = rows_page(client, kind="spending", month="2026-11", cat="none")
    assert "Cash" in html or "Cash" in none
    assert "Total of 1 row" in none and "₹4,000.00" in none


def test_net_click_through_shows_both_and_net(client, books):
    html = rows_page(client, kind="net", month="2026-11")
    assert "₹86,250.50" in html and "-₹40,000.00" in html and "₹46,250.50" in html


def test_every_dashboard_figure_equals_its_rows(books):
    """The invariant: for the hero, earnings, spending, every category and every trend month,
    the dashboard figure equals the sum of its click-through rows."""
    for y, m in ((2026, 11), (2026, 10)):
        t = services.totals_for_month(books, y, m)
        for kind, figure in (
            ("earnings", t.earnings),
            ("spending", t.spending),
            ("net", t.net_savings),
        ):
            rows = services.source_rows(books, kind, y, m)
            assert services.rows_total(rows, kind) == figure
        for s in services.category_breakdown(books, y, m):
            cat = s.category_id or "none"
            rows = services.source_rows(books, "spending", y, m, cat)
            assert services.rows_total(rows, "spending") == s.amount
    for tm in services.trend(books, 2026, 11, 12):
        rows = services.source_rows(books, "earnings", tm.year, tm.month)
        assert services.rows_total(rows, "earnings") == tm.totals.earnings
        rows = services.source_rows(books, "spending", tm.year, tm.month)
        assert services.rows_total(rows, "spending") == tm.totals.spending


def test_links_on_dashboard_point_at_rows(client, books):
    html = page(client)
    assert "/dashboard/rows/?kind=earnings&amp;month=2026-11" in html
    assert "/dashboard/rows/?kind=spending&amp;month=2026-11" in html
    assert "/dashboard/rows/?kind=net&amp;month=2026-11" in html
    assert f"cat={books.food.pk}" in html and "cat=none" in html
    assert "/dashboard/rows/?kind=spending&amp;month=2026-10" in html  # a trend month


def test_click_through_guards(client, books):
    other_cat = Category.objects.unscoped().exclude(user=books).first()
    for params in (
        {"kind": "bogus"},
        {"month": "2026-11"},
        {"kind": "earnings", "cat": "none"},
        {"kind": "spending", "cat": "not-a-uuid"},
        {"kind": "spending", "cat": str(other_cat.pk)},
    ):
        assert client.get(rows_url(**params)).status_code == 404, params


def test_click_through_needs_login(client):
    resp = client.get(rows_url(kind="earnings", month="2026-11"))
    assert resp.status_code == 302 and "login" in resp["Location"]
