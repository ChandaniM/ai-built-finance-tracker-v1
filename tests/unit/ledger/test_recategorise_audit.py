"""T-104 fix round 1: category change is recorded (ids only); imported row text wraps sensibly."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.ledger import services as svc
from apps.ledger.models import Category, Transaction
from apps.privacy.models import AuditEvent
from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
User = get_user_model()
CSS = (Path(__file__).resolve().parents[3] / "src/static/css/app.css").read_text()


def _setup(email):
    u = User.objects.create_user(email, "correct horse battery staple")
    record_consent(u)
    svc.ensure_default_categories(u)
    c = Client()
    c.force_login(u)
    other = Category.objects.for_user(u).get(name="Other")
    t = Transaction.objects.create(
        user=u,
        category=other,
        txn_date=date(2026, 11, 3),
        amount=Decimal("250.50"),
        note="Secret coffee note",
        source="import",
    )
    return u, c, t, other


def test_category_change_records_audit_event_with_ids_only():
    u, c, t, _ = _setup("aud1@example.com")
    food = Category.objects.for_user(u).exclude(name="Other").first()
    r = c.post(reverse("ledger:recategorise", args=[t.pk]), {"category": str(food.pk)})
    assert r.status_code == 302
    ev = AuditEvent.objects.get(user_id=u.pk, action="category_change")
    assert (ev.object_type, ev.object_id) == ("Transaction", str(t.pk))
    dump = repr(vars(ev)).lower()
    assert "250" not in dump and "coffee" not in dump and food.name.lower() not in dump


def test_same_category_records_nothing():
    u, c, t, other = _setup("aud2@example.com")
    c.post(reverse("ledger:recategorise", args=[t.pk]), {"category": str(other.pk)})
    assert not AuditEvent.objects.filter(user_id=u.pk, action="category_change").exists()


def test_invalid_category_records_nothing():
    u, c, t, _ = _setup("aud3@example.com")
    r = c.post(reverse("ledger:recategorise", args=[t.pk]), {"category": "nope"})
    assert r.status_code == 400
    assert not AuditEvent.objects.filter(user_id=u.pk, action="category_change").exists()


def test_imported_row_text_wraps_at_word_breaks():
    assert ".exp-note { font-weight: 700; overflow-wrap: break-word; }" in CSS
    assert ".exp-actions--cat { grid-column: 1 / -1; }" in CSS
    u, c, t, _ = _setup("aud4@example.com")
    html = c.get(reverse("ledger:index") + "?month=2026-11").content.decode()
    assert "exp-actions--cat" in html
