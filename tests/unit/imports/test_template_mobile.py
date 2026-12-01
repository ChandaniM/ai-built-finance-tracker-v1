"""T-037 B-2: no sideways scroll at 390 px. No browser here, so this checks the mechanism:
the table has no inline fixed layout and its stylesheet stacks the cells under 640 px.
The real 390 px measurement is for the tester (browser)."""

from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
CSS = Path(__file__).resolve().parents[3] / "src" / "static" / "imports" / "template.css"


def test_page_uses_stacking_table_with_labels():
    user = get_user_model().objects.create_user("m@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    html = c.get(reverse("imports:template")).content.decode()
    assert 'class="tpl-table"' in html
    assert "imports/template.css" in html
    assert "padding:6px" not in html
    assert html.count('data-label="Example"') >= 1


def test_css_stacks_below_640px():
    css = CSS.read_text()
    assert "@media (max-width:640px)" in css
    assert "display:block" in css and "overflow-wrap:anywhere" in css
