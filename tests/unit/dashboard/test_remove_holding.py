"""Sold holdings can be removed (holdings are snapshots: a newer file never deletes a row, so a
sold fund used to count in the totals forever)."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.investments.models import Holding
from apps.privacy.models import AuditEvent
from apps.profiles.models import Profile, record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
pytestmark = pytest.mark.django_db


def make_user(email):
    u = User.objects.create_user(email, "correct horse battery staple")
    record_consent(u)
    p = complete_onboarding(u)
    p.onboarding_step = Profile.STEP2_DONE
    p.save()
    return u


def hold(user, name, invested, current):
    return Holding.objects.create(
        user=user, asset_type="mutual_fund", name_or_symbol=name, units_or_qty=Decimal("1"),
        invested_amount=Decimal(invested), current_value=Decimal(current),
        as_of_date=date(2026, 11, 28),
    )  # fmt: skip


def test_remove_own_holding_updates_totals_and_audits(client):
    user = make_user("asha@example.com")
    client.force_login(user)
    sold = hold(user, "Old Fund", "1000.00", "1500.00")
    hold(user, "Kept Fund", "2000.00", "2100.00")

    page = client.get(reverse("dashboard:investments")).content.decode()
    assert "Remove" in page and reverse("dashboard:remove_holding", args=[sold.id]) in page

    resp = client.post(reverse("dashboard:remove_holding", args=[sold.id]))
    assert resp.status_code == 302 and resp["Location"] == reverse("dashboard:investments")
    assert not Holding.objects.unscoped().filter(id=sold.id).exists()
    ev = AuditEvent.objects.get(action=AuditEvent.HOLDING_DELETE)
    assert (ev.object_type, ev.object_id, ev.user_id) == ("Holding", str(sold.id), user.pk)

    page = client.get(reverse("dashboard:investments")).content.decode()
    assert "Old Fund removed" in page and "2,000.00" in page and "3,000.00" not in page


def test_cannot_remove_another_users_holding(client):
    owner = make_user("owner@example.com")
    other = make_user("other@example.com")
    theirs = hold(owner, "Their Fund", "1000.00", "1100.00")
    client.force_login(other)
    resp = client.post(reverse("dashboard:remove_holding", args=[theirs.id]))
    assert resp.status_code == 404
    assert Holding.objects.unscoped().filter(id=theirs.id).exists()
    assert not AuditEvent.objects.filter(action=AuditEvent.HOLDING_DELETE).exists()


def test_remove_needs_post_and_login(client):
    user = make_user("asha@example.com")
    h = hold(user, "Fund", "1.00", "1.00")
    url = reverse("dashboard:remove_holding", args=[h.id])
    resp = client.post(url)  # not logged in
    assert resp.status_code == 302 and "/accounts/login" in resp["Location"]
    client.force_login(user)
    assert client.get(url).status_code == 405
    assert Holding.objects.unscoped().filter(id=h.id).exists()
