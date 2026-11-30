"""Regression for BUG-S0-1: static files must be served by the RUNNING app (gunicorn).

Django's test client does not exercise gunicorn or the static handler, so this test talks to a
live server over HTTP. It runs only when LIVE_APP_URL is set (compose `test` service sets it to
http://app:8000); on the host it is skipped.
"""

import os
import re
import urllib.error
import urllib.request

import pytest

LIVE = os.environ.get("LIVE_APP_URL", "")
pytestmark = pytest.mark.skipif(not LIVE, reason="LIVE_APP_URL not set (live-container test)")

REF = re.compile(r"""(?:href|src)=["'](/static/[^"']+)["']""")


def _get(path: str):
    req = urllib.request.Request(LIVE + path, headers={"Host": "localhost"})  # noqa: S310
    try:
        return urllib.request.urlopen(req, timeout=10)  # noqa: S310
    except urllib.error.HTTPError as exc:
        return exc


def test_every_static_file_referenced_by_page_is_served():
    page = _get("/accounts/login/")  # "/" now needs login and consent (T-020)
    assert page.status == 200
    urls = REF.findall(page.read().decode())
    assert urls, "page references no /static/ files; template or regex changed"
    expected = {"css": "text/css", "js": "javascript"}
    for url in urls:
        resp = _get(url)
        assert resp.status == 200, f"{url} -> {resp.status}"
        body = resp.read()
        assert body, f"{url} is empty"
        ext = url.rsplit(".", 1)[-1]
        if ext in expected:
            assert expected[ext] in resp.headers["Content-Type"], url
