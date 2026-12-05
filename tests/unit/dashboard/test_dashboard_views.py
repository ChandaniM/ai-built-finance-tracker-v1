"""T-049, T-050, T-052, T-053: dashboard page, empty state, month picker, speed."""

import random
import time
import warnings
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.ledger.models import Transaction
from apps.profiles.models import Profile, record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
pytestmark = pytest.mark.django_db


@pytest.fixture
def client_for(client):
    def make(step=Profile.STEP2_DONE):
        user = User.objects.create_user("asha@example.com", "correct horse battery staple")
        record_consent(user)
        profile = complete_onboarding(user)
        profile.onboarding_step = step
        profile.save()
        client.force_login(user)
        return user

    return make


def add(user, when, amount, kind):
    Transaction.objects.create(
        user=user, txn_date=when, amount=Decimal(amount), type=kind,
        direction="in" if kind == "income" else "out",
    )  # fmt: skip


def test_empty_state_has_no_figures_and_prompts_step2(client, client_for):
    client_for(step=Profile.STEP2_SKIPPED)
    html = client.get("/").content.decode()
    assert "Nothing to show yet" in html
    assert "Finish step 2" in html
    assert "₹0" not in html
    assert "Net savings" not in html


def test_month_defaults_to_current_month(client, client_for):
    user = client_for()
    today = timezone.localdate()
    add(user, today.replace(day=1), "50000.00", "income")
    add(user, today.replace(day=1), "20000.00", "expense")
    html = client.get("/").content.decode()
    assert "₹30,000" in html
    assert today.strftime("%B %Y") in html


def test_indian_grouping_and_figures(client, client_for):
    user = client_for()
    today = timezone.localdate().replace(day=1)
    add(user, today, "1320000.00", "income")
    add(user, today, "85000.50", "expense")
    html = client.get(f"/dashboard/?month={today:%Y-%m}").content.decode()
    assert "₹13,20,000" in html
    assert "₹85,000.50" in html
    assert "₹12,34,999.50" in html  # net savings


def test_deficit_is_not_colour_only(client, client_for):
    user = client_for()
    today = timezone.localdate().replace(day=1)
    add(user, today, "10000.00", "income")
    add(user, today, "12500.00", "expense")
    html = client.get("/").content.decode()
    assert "-₹2,500" in html  # sign
    assert "Deficit" in html  # word
    assert "overspent" in html  # trend label


def test_month_with_no_data_says_so_not_zero(client, client_for):
    user = client_for()
    today = timezone.localdate().replace(day=1)
    add(user, today, "10000.00", "income")
    old = (today - timedelta(days=200)).replace(day=1)
    html = client.get(f"/?month={old:%Y-%m}").content.decode()
    assert f"No earnings or spending in {old:%B %Y}" in html
    assert "₹0" not in html


def test_future_month_falls_back_to_current(client, client_for):
    user = client_for()
    today = timezone.localdate().replace(day=1)
    add(user, today, "10000.00", "income")
    html = client.get("/?month=2999-01").content.decode()
    assert today.strftime("%B %Y") in html


def test_requires_login(client):
    assert client.get("/dashboard/").status_code == 302


def test_other_users_data_not_shown(client, client_for):
    client_for()
    other = User.objects.create_user("ravi@example.com", "correct horse battery staple")
    add(other, timezone.localdate().replace(day=1), "777777.00", "income")
    html = client.get("/").content.decode()
    assert "7,77,777" not in html
    assert "Nothing to show yet" in html


def test_5000_transactions_under_2_seconds(client, client_for):
    """T-053 measurement. Uses the existing (user, txn_date) index; see the dev-C report."""
    user = client_for()
    rnd = random.Random(7)  # noqa: S311 - test data only, seeded for repeatability
    today = timezone.localdate()
    rows = []
    for i in range(5000):
        kind = "income" if i % 10 == 0 else "expense"
        rows.append(
            Transaction(
                user=user,
                txn_date=today - timedelta(days=rnd.randint(0, 180)),
                amount=Decimal(rnd.randint(100, 90000)) / 100,
                type=kind,
                direction="in" if kind == "income" else "out",
            )
        )
    Transaction.objects.unscoped().bulk_create(rows)
    client.get("/")  # warm-up: templates, static finders
    with CaptureQueriesContext(connection) as ctx:
        start = time.perf_counter()
        response = client.get("/")
        elapsed = time.perf_counter() - start
    # Reported as a warning only so the number shows in the summary of a normal run.
    warnings.warn(
        f"MEASURED dashboard, 5000 rows: {elapsed * 1000:.0f} ms, {len(ctx)} queries", stacklevel=1
    )
    assert response.status_code == 200
    assert elapsed < 2.0
    # no per-row or per-month loops (12 + 1 investments, Sprint 6; +1 category breakdown, T-103)
    assert len(ctx) <= 14
