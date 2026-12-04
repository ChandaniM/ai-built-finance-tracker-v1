"""T-061 addition: /favicon.ico must not 404 (console error on first load); CSP stays strict."""

from pathlib import Path

from django.test import Client

TEMPLATES = Path(__file__).resolve().parents[2] / "src" / "templates"


def test_favicon_ico_redirects_to_static_svg():
    r = Client().get("/favicon.ico")
    assert r.status_code == 302
    assert r["Location"].endswith("img/favicon.svg")


def test_favicon_svg_is_served_as_static_file():
    svg = Path(__file__).resolve().parents[2] / "src" / "static" / "img" / "favicon.svg"
    assert svg.read_text().startswith("<svg")


def test_every_base_template_links_the_icon():
    for name in ("base.html", "base_auth.html", "413.html", "500_plain.html"):
        assert 'rel="icon"' in (TEMPLATES / name).read_text(), name


def test_login_page_links_icon_and_csp_allows_it():
    r = Client().get("/accounts/login/")
    assert b'rel="icon"' in r.content
    assert "img-src 'self'" in r["Content-Security-Policy"]
