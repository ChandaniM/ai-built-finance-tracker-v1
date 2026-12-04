"""T-020: data pages need login AND consent; user A cannot read user B's records."""

import pytest
from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from apps.core.scoped import UnscopedQueryError, get_for_user_or_404
from apps.profiles.models import Consent, record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"

# Routes that anonymous visitors may open. Everything else must be guarded.
PUBLIC_PREFIXES = ("accounts/", "healthz/", "favicon.ico")
# Needs login only (the consent screen itself cannot require consent).
# DELIBERATE (Sprint 7, T-057/T-058): "account/delete-all/" needs login but NOT consent, because
# the consent "declined" page offers "Delete this account" and a user who declined must still be
# able to delete. The page shows no stored data, only the type-DELETE form. "account/deleted/"
# shows a server-signed receipt (no user data) and sends anything else to sign-in.
LOGIN_ONLY = ("consent/", "account/delete-all/", "account/deleted/")


def _routes(patterns=None, prefix=""):
    for p in patterns if patterns is not None else get_resolver().url_patterns:
        if isinstance(p, URLResolver):
            yield from _routes(p.url_patterns, prefix + str(p.pattern))
        elif isinstance(p, URLPattern):
            yield prefix + str(p.pattern)


def test_route_inventory_is_not_empty():
    routes = list(_routes())
    assert "" in routes and any(r.startswith("accounts/") for r in routes)


def test_every_non_public_route_redirects_anonymous_to_login():
    guarded = [r for r in _routes() if "<" not in r and not r.startswith(PUBLIC_PREFIXES)]
    assert "" in guarded
    for route in guarded:
        r = Client().get("/" + route)
        assert r.status_code == 302, route
        assert r.url.startswith(reverse("accounts:login")), route


def test_every_data_route_sends_signed_in_user_without_consent_to_consent_screen():
    u = User.objects.create_user("noconsent@example.com", PW)
    c = Client()
    c.force_login(u)
    data_routes = [
        r
        for r in _routes()
        if "<" not in r and not r.startswith(PUBLIC_PREFIXES) and not r.startswith(LOGIN_ONLY)
    ]
    assert "" in data_routes
    for route in data_routes:
        r = c.get("/" + route)
        assert r.status_code == 302 and r.url == reverse("profiles:consent"), route


def test_signed_in_user_with_consent_reaches_data_page():
    u = User.objects.create_user("ok@example.com", PW)
    record_consent(u)
    complete_onboarding(u)
    c = Client()
    c.force_login(u)
    assert c.get("/").status_code == 200


def test_anonymous_redirect_keeps_next_so_user_returns_after_login():
    r = Client().get("/")
    assert r.url == reverse("accounts:login") + "?next=/"


def test_health_stays_public():
    assert Client().get("/healthz/").status_code == 200


# ---------------- user isolation (arch s.6, s.9) ----------------
@pytest.fixture
def a():
    return User.objects.create_user("a@example.com", PW)


@pytest.fixture
def b():
    return User.objects.create_user("b@example.com", PW)


def test_for_user_returns_only_own_rows(a, b):
    ca, cb = record_consent(a), record_consent(b)
    assert list(Consent.objects.for_user(a)) == [ca]
    assert list(Consent.objects.for_user(b)) == [cb]


def test_user_a_cannot_fetch_user_b_row_by_id(a, b):
    cb = record_consent(b)
    with pytest.raises(Http404):
        get_for_user_or_404(Consent, a, pk=cb.pk)
    assert get_for_user_or_404(Consent, b, pk=cb.pk) == cb


def test_missing_and_foreign_ids_look_the_same(a, b):
    cb = record_consent(b)
    for pk in (cb.pk, cb.pk + 999):
        with pytest.raises(Http404):
            get_for_user_or_404(Consent, a, pk=pk)


def test_unscoped_queries_are_refused(a):
    record_consent(a)
    for call in (
        lambda: Consent.objects.all(),
        lambda: Consent.objects.filter(pk=1),
        lambda: Consent.objects.get(pk=1),
        lambda: Consent.objects.count(),
    ):
        with pytest.raises((UnscopedQueryError, TypeError)):
            call()


def test_create_without_owner_refused():
    with pytest.raises(UnscopedQueryError):
        Consent.objects.create(notice_version="x")


def test_for_user_refuses_anonymous_and_unsaved_users():
    from django.contrib.auth.models import AnonymousUser

    with pytest.raises(UnscopedQueryError):
        Consent.objects.for_user(AnonymousUser())
    with pytest.raises(UnscopedQueryError):
        Consent.objects.for_user(None)


def test_user_b_consent_does_not_unlock_user_a_pages(a, b):
    record_consent(b)
    c = Client()
    c.force_login(a)
    r = c.get("/")
    assert r.status_code == 302 and r.url == reverse("profiles:consent")


def test_consent_screen_never_shows_other_users_consent_date(a, b):
    record_consent(b)
    c = Client()
    c.force_login(a)
    assert "You agreed on" not in c.get(reverse("profiles:consent")).content.decode()
