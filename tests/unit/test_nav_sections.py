"""Sidebar sections: every nav link opens a real, guarded page (no dead '#' links)."""
# ruff: noqa: F811, F401  (pytest fixtures imported from test_onboarding)

import re

import pytest
from django.test import Client

from tests.unit.conftest_onboarding import complete_onboarding
from tests.unit.test_onboarding import client, user  # noqa: F401  (fixtures reused)

pytestmark = pytest.mark.django_db
SECTIONS = {
    "expenses": "Expenses",
    "investments": "Investments",
    "imports": "Imports",
    "account": "Account",
}


def nav_links(html):
    side = re.search(r"<aside.*?</aside>", html, re.S).group(0)
    tab = re.search(r'<nav class="tabbar.*?</nav>', html, re.S).group(0)
    return re.findall(r'<a [^>]*href="([^"]*)"', side), re.findall(r'<a [^>]*href="([^"]*)"', tab)


def test_every_sidebar_and_tabbar_link_resolves_to_200_and_none_is_hash(client, user):
    complete_onboarding(user)
    home = client.get("/").content.decode()
    side, tab = nav_links(home)
    assert len(side) == 6 and len(tab) == 5  # sidebar: brand link plus the five items
    assert {"/expenses/", "/investments/", "/imports/", "/account/"} <= set(side) & set(tab)
    for href in side + tab:
        assert href not in ("#", "") and not href.startswith("#"), href
        assert client.get(href).status_code == 200, href


PLACEHOLDER: tuple[str, ...] = ()  # none left: Investments became a real page (Sprint 6, Dev C)
REAL = {
    "investments": ["No investments yet", "Import a SIP file"],  # empty-state holdings page
    "account": ["Your details", "Delete all my data", "Read the privacy notice"],  # Sprint 7 page
    "expenses": ['class="monthnav"', "All your spending for the month"],  # expense list
    "imports": ['type="file"', 'name="statement"', "Check file"],  # upload page
}


def assert_active(html, key):
    assert f"<h1>{SECTIONS[key]}</h1>" in html
    assert html.count('aria-current="page"') >= 1
    side = re.search(r"<aside.*?</aside>", html, re.S).group(0)
    current = re.search(r'<a href="[^"]*" title="([^"]+)" aria-current="page"', side)
    assert current and current.group(1) == SECTIONS[key]


@pytest.mark.parametrize("key", PLACEHOLDER)
def test_section_page_is_active_and_says_it_arrives_later(client, user, key):
    complete_onboarding(user)
    html = client.get(f"/{key}/").content.decode()
    assert_active(html, key)
    assert "arrives in a later update" in html
    main = re.search(r"<main.*?</main>", html, re.S).group(0)
    assert not re.search(r"\d", re.sub(r"<[^>]+>", " ", main))  # no invented dates or figures


@pytest.mark.parametrize("key", REAL)
def test_real_section_page_is_active_and_is_not_the_placeholder(client, user, key):
    complete_onboarding(user)
    r = client.get(f"/{key}/")
    assert r.status_code == 200
    html = r.content.decode()
    assert_active(html, key)
    assert "arrives in a later update" not in html
    assert "Nothing is missing on your side" not in html
    for marker in REAL[key]:
        assert marker in html, marker


@pytest.mark.parametrize("key", SECTIONS)
def test_section_pages_need_login_and_consent(key):
    anon = Client().get(f"/{key}/")
    assert anon.status_code == 302 and "/accounts/login/" in anon.url


@pytest.mark.parametrize("key", SECTIONS)
def test_section_without_consent_goes_to_consent(key, db):
    from apps.accounts.models import User

    u = User.objects.create_user("noconsent@example.com", "correct horse battery staple")
    c = Client()
    c.force_login(u)
    r = c.get(f"/{key}/")
    assert r.status_code == 302 and r.url.endswith("/consent/")
