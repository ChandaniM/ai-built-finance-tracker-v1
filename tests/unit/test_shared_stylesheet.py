"""Design consistency fix (audit 2026-12-02): every page loads the ONE stylesheet app.css, the
per-app stylesheets are gone, and templates no longer use retired class names or inline styles."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import Client

from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
TEMPLATES = Path(settings.BASE_DIR) / "templates"
STATIC = Path(settings.BASE_DIR) / "static"
RETIRED = {
    "callout", "nomargin", "err-c", "narrow-card", "confirm-card", "dash-empty", "exp-empty",
    "ghost", "danger-o", "danger-t", "tpl-table", "stack-m", "kv", "scroll", "tbl", "secondary",
    "sm", "danger", "msgs", "content-narrow", "slip-row", "monthnav", "sel",
}  # fmt: skip
PAGES = [
    "/accounts/login/",
    "/accounts/signup/",
    "/accounts/reset/",
    "/",
    "/expenses/",
    "/imports/",
    "/imports/template/",
    "/investments/",
    "/account/",
    "/account/delete-all/",
    "/consent/",
    "/onboarding/step-1/",
]


@pytest.fixture
def client():
    user = get_user_model().objects.create_user("css@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    return c


def test_only_the_shared_stylesheets_exist():
    names = {p.name for p in STATIC.rglob("*.css")}
    assert names == {"app.css", "tokens.css", "fonts.css"}


@pytest.mark.parametrize("path", PAGES)
def test_each_page_links_app_css_and_no_other_app_stylesheet(client, path):
    r = client.get(path, follow=True)
    html = r.content.decode()
    assert r.status_code == 200, path
    assert "/static/css/app.css" in html, path
    links = re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)
    assert [Path(u).name for u in links] == ["fonts.css", "tokens.css", "app.css"], path


def test_413_404_500_templates_link_app_css_and_are_styled():
    for name, ctx in (("413.html", {"max_mb": 10}), ("500_plain.html", {})):
        html = render_to_string(name, ctx)
        assert "/static/css/app.css" in html and 'class="btn' in html
    for name in ("404.html", "500.html"):
        html = render_to_string(name, request=None)
        assert "/static/css/app.css" in html and "empty-state" in html and "<h1>" in html


def test_404_page_is_the_styled_template_when_not_debug(client, settings):
    settings.DEBUG = False
    html = client.get("/no-such-page/").content.decode()
    assert "We could not find that page" in html and "empty-state" in html
    assert 'class="side' in html  # signed in: sidebar present (Owner default)


def test_templates_use_no_retired_class_names_or_spacing_inline_styles():
    for path in TEMPLATES.rglob("*.html"):
        text = path.read_text()
        for attr in re.findall(r'class="([^"]*)"', text):
            used = RETIRED & set(attr.split())
            assert not used, f"retired class {used} in {path.name}"
        for m in re.finditer(r'style="([^"]*)"', text):
            assert m.group(1).startswith("width:{{"), f"inline style in {path.name}: {m.group(0)}"
