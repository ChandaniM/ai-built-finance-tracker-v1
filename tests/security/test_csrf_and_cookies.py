"""T-060 / arch s.6: CSRF on every POST; session and CSRF cookie flags in staging and prod."""

import importlib
import secrets
import sys

import pytest
from django.conf import settings
from django.core.checks import run_checks
from django.test import Client, override_settings
from django.urls import resolve

from tests.security.conftest import signed_in
from tests.security.routes import NEUTRAL_PARAMS, all_routes, fill

pytestmark = pytest.mark.django_db
DB_VARS = ["DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT"]


def _urls(a_objects) -> list[str]:
    values = {
        **NEUTRAL_PARAMS,
        "pk": a_objects["pk"],
        "doc_id": a_objects["doc_id"],
        "match_id": a_objects["match_id"],
        "holding_id": a_objects["holding_id"],
        "user_id": a_objects["user_id"],
        "batch_id": a_objects["batch_ids"][0],
    }
    return [fill(r, values) for r in all_routes()]


def test_middleware_and_no_view_is_csrf_exempt(a_objects):
    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE
    urls = _urls(a_objects)
    assert len(urls) >= 30
    for url in urls:
        view = resolve(url).func
        assert not getattr(view, "csrf_exempt", False), f"{url} is csrf_exempt"


def test_every_post_without_a_csrf_token_is_forbidden(user_a, a_objects):
    signed = signed_in(user_a, enforce_csrf_checks=True)
    anon = Client(enforce_csrf_checks=True)
    for url in _urls(a_objects):
        for client in (signed, anon):
            r = client.post(url, {"confirm": "DELETE"})
            assert r.status_code == 403, (url, r.status_code)


def test_post_with_a_wrong_csrf_token_is_forbidden(user_a, a_objects):
    client = signed_in(user_a, enforce_csrf_checks=True)
    for url in _urls(a_objects)[:10]:
        r = client.post(url, {"csrfmiddlewaretoken": "x" * 64}, HTTP_X_CSRFTOKEN="y" * 64)
        assert r.status_code == 403, url


def test_post_with_a_valid_csrf_token_gets_past_csrf(user_a):
    client = signed_in(user_a, enforce_csrf_checks=True)
    page = client.get("/account/delete-all/")
    token = page.cookies["csrftoken"].value
    r = client.post("/account/delete-all/", {"confirm": "nope", "csrfmiddlewaretoken": token})
    assert r.status_code == 400  # the view's own "type DELETE" error; CSRF (403) was passed


@pytest.fixture
def prod_env(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", secrets.token_urlsafe(64))
    monkeypatch.setenv("ALLOWED_HOSTS", "app.example.test")
    monkeypatch.delenv("SECURE_SSL_REDIRECT", raising=False)
    for name in DB_VARS:
        monkeypatch.setenv(name, "dummy")


@pytest.mark.parametrize("module", ["config.settings.prod", "config.settings.staging"])
def test_cookie_and_transport_flags_in_deployed_settings(prod_env, module):
    for mod in [m for m in sys.modules if m.startswith("config.settings")]:
        del sys.modules[mod]
    s = importlib.import_module(module)
    assert s.DEBUG is False
    assert s.SESSION_COOKIE_SECURE is True
    assert s.SESSION_COOKIE_HTTPONLY is True
    assert s.SESSION_COOKIE_SAMESITE in ("Lax", "Strict")
    assert s.CSRF_COOKIE_SECURE is True
    assert s.CSRF_COOKIE_SAMESITE in ("Lax", "Strict")
    assert s.SECURE_SSL_REDIRECT is True  # default; only an explicit env var turns it off
    assert s.SECURE_HSTS_SECONDS >= 31536000 and s.SECURE_HSTS_INCLUDE_SUBDOMAINS is True
    assert s.SECURE_CONTENT_TYPE_NOSNIFF is True
    assert s.X_FRAME_OPTIONS == "DENY"
    assert s.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
    assert s.SESSION_COOKIE_AGE <= 30 * 60  # idle timeout backstop (FR-20)
    assert "django.middleware.csrf.CsrfViewMiddleware" in s.MIDDLEWARE
    assert "django.contrib.admin" not in s.INSTALLED_APPS  # admin site not exposed

    keys = (
        "DEBUG SECRET_KEY SESSION_COOKIE_SECURE SESSION_COOKIE_HTTPONLY CSRF_COOKIE_SECURE "
        "SECURE_SSL_REDIRECT SECURE_HSTS_SECONDS SECURE_HSTS_INCLUDE_SUBDOMAINS "
        "SECURE_CONTENT_TYPE_NOSNIFF X_FRAME_OPTIONS MIDDLEWARE"
    ).split()
    with override_settings(**{k: getattr(s, k) for k in keys}):
        findings = run_checks(include_deployment_checks=True, tags=["security"])
    # SECURE_HSTS_PRELOAD (W021) is a deliberate non-goal: preload is irreversible.
    assert [f.id for f in findings if f.id != "security.W021"] == []


def test_dev_cookies_are_still_httponly_and_samesite():
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_SAMESITE == "Lax"
