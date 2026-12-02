"""T-117: S5-5 (IST greeting and dates), S5-6 (2 decimals on Expenses and import preview)."""

from datetime import UTC, datetime
from decimal import Decimal
from unittest import mock

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.ledger.models import Transaction
from apps.profiles.models import record_consent
from tests.unit.conftest_onboarding import complete_onboarding

pytestmark = pytest.mark.django_db


@pytest.fixture
def user_client():
    user = get_user_model().objects.create_user("ist@example.com", "correct horse battery staple")
    record_consent(user)
    complete_onboarding(user)
    c = Client()
    c.force_login(user)
    return user, c


def test_time_zone_is_ist_and_storage_stays_tz_aware():
    assert settings.TIME_ZONE == "Asia/Kolkata"
    assert settings.USE_TZ is True


@pytest.mark.parametrize(
    ("utc_hour", "utc_min", "word"),
    [
        (2, 53, "Good morning"),
        (6, 30, "Good afternoon"),
        (13, 0, "Good evening"),
        (20, 0, "Good night"),
    ],
)
def test_greeting_follows_ist_not_utc(user_client, utc_hour, utc_min, word):
    # 02:53 UTC is 08:23 IST (the S5-5 report said "Good night" there)
    user, _ = user_client
    c = Client()
    fixed = datetime(2026, 12, 2, utc_hour, utc_min, tzinfo=UTC)
    with mock.patch("django.utils.timezone.now", return_value=fixed):
        c.force_login(user)  # inside the patch so the idle-timeout clock matches the fixed time
        assert timezone.localtime().hour == (utc_hour * 60 + utc_min + 330) // 60 % 24
        html = c.get(reverse("dashboard:index")).content.decode()
    assert word in html


def test_expenses_list_always_shows_two_decimals(user_client):
    user, c = user_client
    today = timezone.localdate()
    for amt in ("1299", "450.25"):
        Transaction.objects.create(user=user, txn_date=today, amount=Decimal(amt), note=f"n{amt}")
    html = c.get(reverse("ledger:index")).content.decode()
    assert "₹1,299.00" in html and "₹450.25" in html
