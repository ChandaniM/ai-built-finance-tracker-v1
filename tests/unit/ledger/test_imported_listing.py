"""B-3: the Expenses list shows manual AND imported spending; total matches the dashboard."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.dashboard.services import totals_for_month
from apps.ledger import services as svc
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup():
    user = get_user_model().objects.create_user("lst@example.com", "correct horse battery staple")
    record_consent(user)
    d = date(2026, 11, 10)
    manual = Transaction.objects.create(
        user=user, txn_date=d, amount=Decimal("100.00"), note="Manual tea", source="manual"
    )
    imp = Transaction.objects.create(
        user=user, txn_date=d, amount=Decimal("250.50"), note="Bank coffee", source="import"
    )
    Transaction.objects.create(
        user=user,
        txn_date=d,
        amount=Decimal("9000"),
        note="Salary row",
        source="import",
        type="income",
        direction="in",
    )
    c = Client()
    c.force_login(user)
    return user, c, manual, imp


def test_service_lists_imported_and_total_matches_dashboard(setup):
    user, _, _, _ = setup
    assert len(list(svc.list_expenses(user, 2026, 11))) == 2
    total = svc.month_total(user, 2026, 11)
    assert total == Decimal("350.50")
    assert total == totals_for_month(user, 2026, 11).spending


def test_page_shows_imported_label_and_actions_only_for_manual(setup):
    _, c, manual, imp = setup
    html = c.get(reverse("ledger:index") + "?month=2026-11").content.decode()
    assert "Bank coffee" in html and "Manual tea" in html
    assert html.count('class="exp-tag">Imported<') == 1
    assert "Salary row" not in html
    assert reverse("ledger:edit", args=[manual.pk]) in html
    assert reverse("ledger:edit", args=[imp.pk]) not in html
    assert reverse("ledger:delete", args=[imp.pk]) not in html
    assert "350.50" in html
    assert c.get(reverse("ledger:edit", args=[imp.pk])).status_code == 404
