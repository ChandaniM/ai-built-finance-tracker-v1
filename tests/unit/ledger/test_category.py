"""T-028: Category model and default list."""

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.core.scoped import UnscopedQueryError
from apps.ledger.models import DEFAULT_CATEGORIES, Category
from apps.ledger.services import ensure_default_categories

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"


@pytest.fixture
def asha():
    return User.objects.create_user("asha@example.com", PW)


@pytest.fixture
def ravi():
    return User.objects.create_user("ravi@example.com", PW)


def test_default_list_is_the_accepted_eight():
    assert DEFAULT_CATEGORIES == (
        "Food",
        "Housing",
        "Transport",
        "Utilities",
        "Shopping",
        "Health",
        "Entertainment",
        "Other",
    )


def test_user_gets_defaults_in_order_once(asha):
    first = ensure_default_categories(asha)
    again = ensure_default_categories(asha)
    assert [c.name for c in first] == list(DEFAULT_CATEGORIES)
    assert all(c.is_default for c in first)
    assert Category.objects.for_user(asha).count() == 8
    assert [c.pk for c in again] == [c.pk for c in first]


def test_categories_are_per_user(asha, ravi):
    ensure_default_categories(asha)
    assert Category.objects.for_user(ravi).count() == 0
    ensure_default_categories(ravi)
    assert Category.objects.unscoped().count() == 16


def test_name_unique_per_user(asha):
    Category.objects.create(user=asha, name="Pets")
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(user=asha, name="Pets")


def test_unscoped_query_is_refused(asha):
    with pytest.raises(UnscopedQueryError):
        Category.objects.all()
