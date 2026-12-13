"""Shared fixtures for the T-060 security suite: two fully set-up users, A (victim) and B."""

from decimal import Decimal

import pytest
from django.test import Client

from apps.documents.models import Document
from apps.imports.models import ImportBatch
from apps.investments.models import Holding
from apps.ledger.models import Transaction
from tests.unit.privacy.helpers import seed_user


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


@pytest.fixture
def user_a(db, media):
    user = seed_user("victim-a@example.com")
    ImportBatch.objects.create(
        user=user,
        kind="sip",
        source_format="csv",
        file_sha256="1" * 64,
        storage_key="",
        rows=[],
    )
    Holding.objects.create(
        user=user,
        asset_type=Holding.STOCK,
        name_or_symbol="ACME",
        units_or_qty=Decimal("1"),
        invested_amount=Decimal("100"),
        current_value=Decimal("110"),
        as_of_date="2026-11-01",
    )
    return user


@pytest.fixture
def user_b(db, media):
    return seed_user("attacker-b@example.com", with_staged_file=False)


def signed_in(user, **kwargs) -> Client:
    client = Client(**kwargs)
    client.force_login(user)
    return client


@pytest.fixture
def a_objects(user_a):
    """Ids of every user-owned object A has, keyed by the URL parameter names in the URLconf."""
    from apps.salary.models import SalaryMatch

    match = SalaryMatch.objects.for_user(user_a).first() or SalaryMatch.objects.create(
        user=user_a,
        transaction=Transaction.objects.for_user(user_a).first(),
        status="differs",
        difference=Decimal("-100"),
    )  # T-119
    return {
        "match_id": str(match.pk),
        "holding_id": str(Holding.objects.for_user(user_a).first().pk),  # sold-holding removal
        "pk": str(Transaction.objects.for_user(user_a).first().pk),
        "doc_id": str(Document.objects.for_user(user_a).first().pk),
        "user_id": str(user_a.pk),
        "batch_ids": [str(b.pk) for b in ImportBatch.objects.for_user(user_a)],
    }
