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


def signup_and_login(op, jar, email):
    """T-108: sign-up redirects to the neutral check-email page and does not sign in, so sign in
    as a user would. Needs the running app to include T-108 (rebuild the app image first)."""
    creds = {"password": PW}
    status, _, headers = form_post(op, jar, APP + "/accounts/signup/", {"email": email, **creds})
    assert status == 302 and headers["Location"] == "/accounts/signup/check-email/"
    assert form_post(op, jar, APP + "/accounts/login/", {"username": email, **creds})[0] == 302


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


# ---------------- Sprint 1 part 2 (T-017 to T-020), live container ----------------
def _mail_for(email):
    msgs = json.load(urllib.request.urlopen(f"{MAIL}/api/v1/search?query=to:{email}", timeout=10))
    return [
        json.load(urllib.request.urlopen(f"{MAIL}/api/v1/message/{m['ID']}", timeout=10))
        for m in msgs["messages"]
    ]


def test_live_password_reset_email_changes_password_and_link_is_single_use():
    email = f"live-{uuid.uuid4().hex[:8]}@example.test"
    op, jar = session()
    signup_and_login(op, jar, email)
    op2, jar2 = session()
    assert form_post(op2, jar2, APP + "/accounts/reset/", {"email": email})[0] == 200
    reset_mail = [m for m in _mail_for(email) if "Reset your" in m["Subject"]]
    assert len(reset_mail) == 1
    link = re.search(r"https?://[^/\s]+(/accounts/reset/[\w-]+/)", reset_mail[0]["Text"]).group(1)
    new = "purple monkey dishwasher lamp"
    # GET the emailed link: token is swapped for a session and redirected to the set-password form
    status, _, headers = call(op2, APP + link)
    assert status == 302
    assert headers["Location"] == "/accounts/reset/set-password/"
    status, _, headers = form_post(
        op2, jar2, APP + "/accounts/reset/set-password/", {"password": new}
    )
    assert status == 302
    assert call(session()[0], APP + link)[0] == 410  # original link is single use
    op3, jar3 = session()
    assert (
        form_post(op3, jar3, APP + "/accounts/login/", {"username": email, "password": PW})[0]
        == 400
    )
    assert (
        form_post(op3, jar3, APP + "/accounts/login/", {"username": email, "password": new})[0]
        == 302
    )


def test_live_unknown_email_reset_gives_same_status_and_sends_nothing():
    email = f"nobody-{uuid.uuid4().hex[:8]}@example.test"
    op, jar = session()
    status, html, _ = form_post(op, jar, APP + "/accounts/reset/", {"email": email})
    assert status == 200 and "a reset link is on its way" in html
    assert _mail_for(email) == []


def test_live_consent_gate_then_data_page_and_timeout_status():
    email = f"live-{uuid.uuid4().hex[:8]}@example.test"
    op, jar = session()
    signup_and_login(op, jar, email)
    status, _, headers = call(op, APP + "/")
    assert status == 302 and headers["Location"] == "/consent/"
    status, html, _ = form_post(op, jar, APP + "/consent/", {})
    assert status == 400 and "Tick the box" in html
    assert form_post(op, jar, APP + "/consent/", {"consent": "on"})[0] == 302
    # consented but no profile yet: "/" resumes onboarding (T-027); that page carries the dialog
    assert call(op, APP + "/")[0] == 302
    status, html, _ = call(op, APP + "/onboarding/step-1/")
    assert status == 200 and "session-dialog" in html
    status, body, _ = call(op, APP + "/accounts/session/status/")
    assert status == 200 and 1700 < json.loads(body)["seconds_left"] <= 1800
    # anonymous visitor is sent to sign-in
    status, _, headers = call(session()[0], APP + "/")
    assert status == 302 and headers["Location"].startswith("/accounts/login/")
