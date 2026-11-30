"""T-011: base template has skip link, landmarks, labelled nav, tokens."""

import re
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders

NAV_LABELS = ["Dashboard", "Expenses", "Investments", "Imports", "Account"]


@pytest.fixture
def html(client, db):
    from apps.accounts.models import User
    from apps.profiles.models import record_consent

    user = User.objects.create_user("shell@example.com", "correct horse battery staple")
    record_consent(user)
    from tests.unit.conftest_onboarding import complete_onboarding

    complete_onboarding(user)
    client.force_login(user)
    response = client.get("/")
    assert response.status_code == 200
    return response.content.decode()


def test_skip_link_is_first_link_and_targets_main(html):
    first_link = re.search(r"<a\b[^>]*>", html).group(0)
    assert 'class="skip"' in first_link
    assert 'href="#main"' in first_link
    assert 'id="main"' in html


def test_landmarks_exist(html):
    assert html.count("<main") == 1
    assert "<header" in html
    assert "<aside" in html
    assert html.count("<nav") == 2  # sidebar + phone tab bar
    assert 'lang="en-IN"' in html
    assert "<h1>" in html


def test_nav_labels_present_in_sidebar_and_tabbar(html):
    sidebar = html.split("<aside", 1)[1].split("</aside>", 1)[0]
    tabbar = html.split('<nav class="tabbar', 1)[1]
    for label in NAV_LABELS:
        assert f'<span class="lbl">{label}</span>' in sidebar
        assert f"<span>{label}</span>" in tabbar


def test_current_page_marked_and_collapse_toggle_has_aria(html):
    assert html.count('aria-current="page"') == 2  # Dashboard in sidebar and tab bar
    assert 'aria-expanded="true"' in html
    assert "Collapse sidebar" in html


def test_tokens_and_assets_exist():
    tokens = finders.find("css/tokens.css")
    assert tokens and finders.find("css/base.css") and finders.find("js/shell.js")
    css = Path(tokens).read_text()
    expected = ["--c-canvas: #f4f6f8", "--c-brand: #1f3a5f", "--c-focus: #2b50aa", "--r-card: 12px"]
    for var in expected:
        assert var in css
