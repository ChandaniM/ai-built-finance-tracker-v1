"""T-021: Profile model, numeric(14,2) money, user scoping."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction

from apps.core.scoped import UnscopedQueryError
from apps.profiles.models import Profile, get_profile

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"


def make(user, **kw):
    data = {
        "name": "Asha",
        "age": 28,
        "monthly_take_home": Decimal("85000.50"),
        "annual_ctc": Decimal("1320000.00"),
    }
    return Profile.objects.create(user=user, **{**data, **kw})


def test_money_roundtrips_as_decimal():
    u = User.objects.create_user("a@example.com", PW)
    make(u)
    p = get_profile(u)
    assert p.monthly_take_home == Decimal("85000.50") and isinstance(p.monthly_take_home, Decimal)
    assert p.onboarding_step == Profile.STEP1_SAVED


def test_money_columns_are_numeric_14_2():
    with connection.cursor() as cur:
        cur.execute(
            "SELECT column_name, data_type, numeric_precision, numeric_scale "
            "FROM information_schema.columns WHERE table_name = %s "
            "AND column_name IN ('monthly_take_home','annual_ctc')",
            [Profile._meta.db_table],
        )
        rows = cur.fetchall()
    assert len(rows) == 2
    assert all(r[1:] == ("numeric", 14, 2) for r in rows), rows


@pytest.mark.parametrize("age", [17, 101])
def test_database_rejects_age_outside_18_100(age):
    u = User.objects.create_user("b@example.com", PW)
    with pytest.raises(IntegrityError), transaction.atomic():
        make(u, age=age)


@pytest.mark.parametrize("field", ["monthly_take_home", "annual_ctc"])
def test_database_rejects_non_positive_money(field):
    u = User.objects.create_user("c@example.com", PW)
    with pytest.raises(IntegrityError), transaction.atomic():
        make(u, **{field: Decimal("0")})


def test_one_profile_per_user():
    u = User.objects.create_user("d@example.com", PW)
    make(u)
    with pytest.raises(IntegrityError), transaction.atomic():
        make(u)


def test_user_a_cannot_see_user_b_profile():
    a = User.objects.create_user("a2@example.com", PW)
    b = User.objects.create_user("b2@example.com", PW)
    make(a, name="Alice")
    pb = make(b, name="Bob")
    assert get_profile(a).name == "Alice"
    assert not Profile.objects.for_user(a).filter(pk=pb.pk).exists()
    with pytest.raises(UnscopedQueryError):
        Profile.objects.all()
