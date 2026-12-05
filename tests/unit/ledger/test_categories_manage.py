"""T-104: re-categorise imported rows; manage categories; isolation; renames show."""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.dashboard.services import totals_for_month
from apps.ledger import services as svc
from apps.ledger.models import Category, Transaction
from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
D = date(2026, 11, 10)


def _user(email):
    u = get_user_model().objects.create_user(email, "correct horse battery staple")
    record_consent(u)
    svc.ensure_default_categories(u)
    c = Client()
    c.force_login(u)
    return u, c


def _cat(u, name):
    return Category.objects.for_user(u).get(name=name)


def _txn(u, source="import", cat=None, note="Bank coffee"):
    return Transaction.objects.create(
        user=u, txn_date=D, amount=Decimal("250.50"), note=note, source=source, category=cat
    )


def test_recategorise_imported_row_changes_only_category():
    u, c = _user("r1@example.com")
    t = _txn(u, cat=_cat(u, "Other"))
    food = _cat(u, "Food")
    r = c.post(reverse("ledger:recategorise", args=[t.pk]), {"category": str(food.pk)})
    assert r.status_code == 302
    t.refresh_from_db()
    assert t.category_id == food.pk
    assert (t.amount, t.txn_date, t.note) == (Decimal("250.50"), D, "Bank coffee")


def test_list_shows_change_category_only_on_imported_rows():
    u, c = _user("r2@example.com")
    _txn(u, source="import", note="imp row")
    _txn(u, source="manual", note="man row")
    html = c.get(reverse("ledger:index") + "?month=2026-11").content.decode()
    assert html.count("Change category") == 1
    assert html.count(">Edit<") == 1


def test_recategorise_rejects_foreign_category():
    u, c = _user("r3@example.com")
    other_user, _ = _user("r3b@example.com")
    t = _txn(u)
    r = c.post(
        reverse("ledger:recategorise", args=[t.pk]), {"category": str(_cat(other_user, "Food").pk)}
    )
    assert r.status_code == 400
    t.refresh_from_db()
    assert t.category_id is None


def test_isolation_404s():
    u, c = _user("i1@example.com")
    v, _ = _user("i2@example.com")
    vt = _txn(v)
    vc = _cat(v, "Food")
    rec = reverse("ledger:recategorise", args=[vt.pk])
    ren = reverse("ledger:category_rename", args=[vc.pk])
    assert c.post(rec, {"category": "x"}).status_code == 404
    assert c.get(ren).status_code == 404
    assert c.post(ren, {"name": "Z"}).status_code == 404
    assert c.post(reverse("ledger:category_delete", args=[vc.pk])).status_code == 404
    assert c.post(reverse("ledger:category_delete", args=["not-a-uuid"])).status_code == 404
    vc.refresh_from_db()
    assert vc.name == "Food"


def test_add_category_and_duplicates():
    u, c = _user("a1@example.com")
    assert c.post(reverse("ledger:categories"), {"name": "Pets"}).status_code == 302
    assert Category.objects.for_user(u).filter(name="Pets").exists()
    names = list(Category.objects.for_user(u).values_list("name", flat=True))
    assert names[-1] == "Other"
    assert c.post(reverse("ledger:categories"), {"name": "pets"}).status_code == 400
    assert c.post(reverse("ledger:categories"), {"name": "  "}).status_code == 400


def test_delete_unused_category():
    u, c = _user("d1@example.com")
    cat = _cat(u, "Health")
    assert c.get(reverse("ledger:category_delete", args=[cat.pk])).status_code == 200
    assert c.post(reverse("ledger:category_delete", args=[cat.pk])).status_code == 302
    assert not Category.objects.for_user(u).filter(name="Health").exists()


def test_delete_used_needs_confirm_then_moves_to_other():
    u, c = _user("d2@example.com")
    cat = _cat(u, "Food")
    t = _txn(u, cat=cat)
    url = reverse("ledger:category_delete", args=[cat.pk])
    assert c.post(url).status_code == 400  # no confirmation
    assert Category.objects.for_user(u).filter(pk=cat.pk).exists()
    assert c.post(url, {"move": "yes"}).status_code == 302
    t.refresh_from_db()
    assert t.category.name == "Other"
    assert not Category.objects.for_user(u).filter(name="Food").exists()


def test_cannot_delete_other_or_last_category():
    u, c = _user("d3@example.com")
    other = _cat(u, "Other")
    assert c.post(reverse("ledger:category_delete", args=[other.pk])).status_code == 400
    assert Category.objects.for_user(u).filter(pk=other.pk).exists()
    # reduce to one category, then the last cannot go
    for cat in Category.objects.for_user(u).exclude(pk=other.pk):
        cat.delete()
    assert svc.can_delete(u, other) == "You need at least one category."


def test_rename_shows_in_list_and_dashboard_totals():
    u, c = _user("n1@example.com")
    food = _cat(u, "Food")
    _txn(u, cat=food)
    ren = reverse("ledger:category_rename", args=[food.pk])
    assert c.post(ren, {"name": "Groceries"}).status_code == 302
    assert "Groceries" in c.get(reverse("ledger:index") + "?month=2026-11").content.decode()
    assert "Groceries" in c.get(reverse("ledger:categories")).content.decode()
    # the dashboard has no per-category figures (see report); totals are unaffected
    assert totals_for_month(u, 2026, 11).spending == Decimal("250.50")


def test_rename_to_existing_name_rejected():
    u, c = _user("n2@example.com")
    food = _cat(u, "Food")
    ren = reverse("ledger:category_rename", args=[food.pk])
    assert c.post(ren, {"name": "housing"}).status_code == 400
    food.refresh_from_db()
    assert food.name == "Food"
