"""T-037 B-2: no sideways scroll at 390 px. No browser in the unit tests, so this checks the
mechanism: the table uses the shared stacking table (no inline fixed layout) and app.css stacks
the cells on phones. The real 390 px measurement is for the tester (browser)."""

from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
CSS = Path(__file__).resolve().parents[3] / "src" / "static" / "css" / "app.css"


def test_page_uses_stacking_table_with_labels():
    user = get_user_model().objects.create_user("m@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    html = c.get(reverse("imports:template")).content.decode()
    assert 'class="table table--stack' in html
    assert "css/app.css" in html
    assert "padding:6px" not in html
    assert html.count('data-label="Example"') >= 1


def test_css_stacks_below_720px():
    css = CSS.read_text()
    phone = css.split("@media (max-width: 719px)")
    assert any(".table--stack tr { display: block;" in block for block in phone)
    assert any("data-label" in block for block in phone)
    assert "overflow-wrap: anywhere" in css
