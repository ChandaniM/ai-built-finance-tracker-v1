"""T-110: strict Content-Security-Policy; no inline scripts, handlers or javascript: URLs."""

import re
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver

from apps.core.csp import CSP_DIRECTIVES
from apps.profiles.models import record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
PW = "correct horse battery staple"
ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "src" / "templates"
STATIC = ROOT / "src" / "static"


def _routes(patterns=None, prefix=""):
    for p in patterns if patterns is not None else get_resolver().url_patterns:
        if isinstance(p, URLResolver):
            yield from _routes(p.url_patterns, prefix + str(p.pattern))
        elif isinstance(p, URLPattern):
            yield prefix + str(p.pattern)


def _directives(header: str) -> dict[str, str]:
    return dict(part.strip().split(" ", 1) for part in header.split(";") if part.strip())


def test_policy_is_strict():
    d = CSP_DIRECTIVES
    assert d["default-src"] == "'self'"
    assert d["script-src"] == "'self'"  # no 'unsafe-inline', no 'unsafe-eval', no hosts
    assert d["style-src"] == "'self'"
    assert d["font-src"] == "'self'"
    assert d["object-src"] == "'none'" and d["frame-ancestors"] == "'none'"
    assert "unsafe-eval" not in " ".join(d.values())
    # the only inline allowance is for style ATTRIBUTES, never scripts
    assert [k for k, v in d.items() if "unsafe-inline" in v] == ["style-src-attr"]


@pytest.mark.django_db
def test_every_page_response_carries_the_header():
    user = User.objects.create_user("csp@example.com", PW)
    record_consent(user)
    complete_onboarding(user)
    anon, signed = Client(), Client()
    signed.force_login(user)
    routes = [r for r in _routes() if "<" not in r and r != "accounts/logout/"]
    assert len(routes) > 10
    for route in routes:
        for c in (anon, signed):
            r = c.get("/" + route)
            h = r.headers.get("Content-Security-Policy")
            assert h, f"/{route} ({r.status_code}) has no CSP"
            assert _directives(h)["script-src"] == "'self'", route
    assert anon.get("/accounts/login/").status_code == 200  # login page
    assert signed.get("/").status_code == 200  # a data page (dashboard)
    assert anon.get("/no-such-page/").headers["Content-Security-Policy"]  # 404 page


@pytest.mark.django_db
def test_413_page_carries_header():
    user = User.objects.create_user("csp2@example.com", PW)
    c = Client()
    c.force_login(user)
    r = c.post("/imports/", {"x": "y"}, headers={"content-length": str(50 * 1024 * 1024)})
    assert r.status_code == 413
    assert r.headers.get("Content-Security-Policy")
    assert "javascript:" not in r.content.decode()


INLINE_SCRIPT = re.compile(r"<script\b(?![^>]*\bsrc=)[^>]*>", re.I)
HANDLER = re.compile(r"""<[a-z][^>]*\s(on[a-z]+)\s*=""", re.I)
JS_URL = re.compile(r"""(href|src|action)\s*=\s*["']\s*javascript:""", re.I)


def _templates():
    files = sorted(TEMPLATES.rglob("*.html"))
    assert len(files) > 20
    return files


def test_no_inline_script_blocks_in_templates():
    bad = [
        str(f.relative_to(TEMPLATES)) for f in _templates() if INLINE_SCRIPT.search(f.read_text())
    ]
    assert bad == [], f"inline <script> (use a static file): {bad}"


def test_no_inline_event_handlers_or_javascript_urls_in_templates():
    bad = [
        str(f.relative_to(TEMPLATES))
        for f in _templates()
        if HANDLER.search(f.read_text()) or JS_URL.search(f.read_text())
    ]
    assert bad == [], f"on* handler or javascript: URL: {bad}"


def test_every_script_tag_points_at_a_static_file_that_exists():
    seen = 0
    for f in _templates():
        tag = r"""<script\b[^>]*\bsrc=["']\{% static '([^']+)' %\}"""
        for m in re.finditer(tag, f.read_text()):
            seen += 1
            assert (STATIC / m.group(1)).is_file(), (f.name, m.group(1))
    assert seen >= 5


def test_no_style_blocks_and_scripts_never_set_style_attributes():
    for f in _templates():
        assert not re.search(r"<style\b", f.read_text(), re.I), f.name
    for js in STATIC.rglob("*.js"):
        text = js.read_text()
        banned = r"""setAttribute\(\s*["']style|cssText|\beval\(|new Function"""
        assert not re.search(banned, text), js.name
        assert "javascript:" not in text, js.name


def test_the_detector_catches_bad_markup():
    assert INLINE_SCRIPT.search("<script>alert(1)</script>")
    assert not INLINE_SCRIPT.search('<script src="/a.js" defer></script>')
    assert HANDLER.search('<button onclick="x()">')
    assert not HANDLER.search("<p>a button is clicked on time</p>")
    assert JS_URL.search('<a href="javascript:history.back()">')
