"""Sprint 3 fix round 1: A-1 user delete, A-2 danger contrast, A-3 overflow CSS, A-5 maxlength."""

import re
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.db.models import RestrictedError

from apps.ledger import services as svc
from apps.ledger.models import Category, Transaction

User = get_user_model()
ROOT = Path(__file__).resolve().parents[3]
CSS = (ROOT / "src/static/css/app.css").read_text()
TOKENS = (ROOT / "src/static/css/tokens.css").read_text()


@pytest.mark.django_db
def test_deleting_user_with_expenses_removes_their_data_only():
    a = User.objects.create_user("a-del@example.com", "correct horse battery staple")
    b = User.objects.create_user("b-del@example.com", "correct horse battery staple")
    for u in (a, b):
        svc.ensure_default_categories(u)
    cat = Category.objects.for_user(a).first()
    Transaction.objects.create(user=a, category=cat, txn_date="2026-12-01", amount=Decimal("250"))
    Transaction.objects.create(
        user=b,
        category=Category.objects.for_user(b).first(),
        txn_date="2026-12-01",
        amount=Decimal("10"),
    )
    a.delete()
    assert Transaction.objects.for_user(b).count() == 1
    assert Category.objects.for_user(b).count() > 0
    assert not Transaction.objects.unscoped().filter(user_id=a.pk).exists()
    assert not Category.objects.unscoped().filter(user_id=a.pk).exists()


@pytest.mark.django_db
def test_deleting_a_category_that_has_expenses_is_still_refused():
    u = User.objects.create_user("c-del@example.com", "correct horse battery staple")
    svc.ensure_default_categories(u)
    cat = Category.objects.for_user(u).first()
    Transaction.objects.create(user=u, category=cat, txn_date="2026-12-01", amount=Decimal("5"))
    with pytest.raises(RestrictedError):
        cat.delete()


def _lum(hexcolor):
    h = hexcolor.lstrip("#")
    ch = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def _ratio(fg, bg):
    hi, lo = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_delete_link_uses_loss_token_with_aa_contrast():
    # shared outline danger button: loss text, loss border, loss-bg hover
    assert re.search(r"\.btn--danger-outline\s*\{[^}]*color:\s*var\(--c-loss\)", CSS)
    assert re.search(r"\.btn--danger-outline:hover\s*\{[^}]*var\(--c-loss-bg\)", CSS)
    loss = re.search(r"--c-loss:\s*(#[0-9a-fA-F]{6})", TOKENS).group(1)
    loss_bg = re.search(r"--c-loss-bg:\s*(#[0-9a-fA-F]{6})", TOKENS).group(1)
    assert _ratio(loss, "#ffffff") >= 4.5  # about 6.5
    assert _ratio(loss, loss_bg) >= 4.5  # hover background


def test_narrow_layout_cannot_force_horizontal_scroll():
    narrow = "".join(CSS.split("@media (max-width: 900px)")[1:])
    assert "minmax(0, 1fr)" in narrow
    assert ".grid > * { min-width: 0; }" in CSS
    assert "overflow-wrap: anywhere" in narrow


def test_note_maxlength_matches_server_limit():
    html = (ROOT / "src/templates/ledger/_form.html").read_text()
    assert 'name="note" type="text" maxlength="200"' in html
    assert Transaction._meta.get_field("note").max_length == 200
