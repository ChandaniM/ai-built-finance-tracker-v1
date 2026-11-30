"""Live check against the running app container and mailpit (T-014, T-015, T-016).

Runs only when LIVE_APP_URL and MAILPIT_URL are set (compose `test` service). Uses plain urllib
with a cookie jar; no data is shared with the unit-test database. Creates one throwaway
account per run in the live dev database (local only).
"""

import http.cookiejar
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

import pytest

APP = os.environ.get("LIVE_APP_URL")
MAIL = os.environ.get("MAILPIT_URL")
pytestmark = pytest.mark.skipif(not (APP and MAIL), reason="LIVE_APP_URL/MAILPIT_URL not set")
PW = "correct horse battery staple"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def session():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect), jar


def call(opener, url, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    try:
        r = opener.open(url, body, timeout=10)
    except urllib.error.HTTPError as e:
        r = e
    return r.status if hasattr(r, "status") else r.code, r.read().decode(), r.headers


def token(jar):
    return next(c.value for c in jar if c.name == "csrftoken")


def form_post(opener, jar, url, data):
    call(opener, url)  # sets csrftoken cookie
    return call(opener, url, {**data, "csrfmiddlewaretoken": token(jar)})


def test_signup_and_login_pages_return_200():
    for path in ("/accounts/signup/", "/accounts/login/"):
        status, html, _ = call(session()[0], APP + path)
        assert status == 200
        assert "csrfmiddlewaretoken" in html
        assert "/static/css/forms.css" in html


def test_signup_sends_mail_to_mailpit_and_link_verifies_once():
    email = f"live-{uuid.uuid4().hex[:8]}@example.test"
    op, jar = session()
    status, _, headers = form_post(
        op, jar, APP + "/accounts/signup/", {"email": email, "password": PW}
    )
    assert status == 302
    msgs = json.load(urllib.request.urlopen(f"{MAIL}/api/v1/search?query=to:{email}", timeout=10))
    assert len(msgs["messages"]) == 1
    mid = msgs["messages"][0]["ID"]
    msg = json.load(urllib.request.urlopen(f"{MAIL}/api/v1/message/{mid}", timeout=10))
    link = re.search(r"https?://[^/\s]+(/accounts/verify/[\w-]+/)", msg["Text"]).group(1)
    assert call(session()[0], APP + link)[0] == 200
    assert call(session()[0], APP + link)[0] == 410  # single use


def test_wrong_login_shows_generic_error_without_revealing_account():
    op, jar = session()
    status, html, _ = form_post(
        op,
        jar,
        APP + "/accounts/login/",
        {"username": f"nobody-{uuid.uuid4().hex[:8]}@example.test", "password": "x" * 14},
    )
    assert status == 400
    assert "Email or password is incorrect" in html
