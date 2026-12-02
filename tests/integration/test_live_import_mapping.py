"""Live check of upload -> column mapping -> preview against the running app container
(T-035, T-036). Runs only when LIVE_APP_URL is set (compose `test` service). One throwaway
account per run in the live dev database (local only). Stops at the preview; the confirm step
is Track B (T-039) and is not exercised here.
"""

import http.cookiejar
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import pytest

APP = os.environ.get("LIVE_APP_URL")
pytestmark = pytest.mark.skipif(not APP, reason="LIVE_APP_URL not set")
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def call(op, url, body=None, headers=None):
    req = urllib.request.Request(APP + url, data=body, headers=headers or {})
    try:
        r = op.open(req, timeout=20)
    except urllib.error.HTTPError as e:
        r = e
    status = r.status if hasattr(r, "status") else r.code
    return status, r.read().decode(), r.headers


def post_form(op, jar, url, data):
    call(op, url)
    token = next(c.value for c in jar if c.name == "csrftoken")
    return call(op, url, urllib.parse.urlencode({**data, "csrfmiddlewaretoken": token}).encode())


def upload(op, jar, url, filename, content):
    call(op, url)
    token = next(c.value for c in jar if c.name == "csrftoken")
    b = "----ft" + uuid.uuid4().hex
    body = (
        (
            f"--{b}\r\n"
            f'Content-Disposition: form-data; name="csrfmiddlewaretoken"\r\n\r\n{token}\r\n'
            f"--{b}\r\n"
            f'Content-Disposition: form-data; name="statement"; filename="{filename}"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode()
        + content
        + f"\r\n--{b}--\r\n".encode()
    )
    return call(op, url, body, {"Content-Type": f"multipart/form-data; boundary={b}"})


def signed_in():
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect)
    email = f"live-{uuid.uuid4().hex[:8]}@example.test"
    post_form(op, jar, "/accounts/signup/", {"email": email, "password": PW})
    post_form(op, jar, "/accounts/login/", {"username": email, "password": PW})  # T-108
    post_form(op, jar, "/consent/", {"consent": "on"})
    return op, jar


def test_upload_to_mapping_to_preview_with_bank_fixture():
    op, jar = signed_in()
    data = (FIXTURES / "bank_statement.csv").read_bytes()
    status, _, headers = upload(op, jar, "/imports/", "bank_statement.csv", data)
    assert status == 302 and "/mapping/" in headers["Location"]
    map_url = headers["Location"]

    status, html, _ = call(op, map_url)
    assert status == 200 and "Match your columns" in html
    assert html.count("Matched") == 4 and "Balance" in html

    fields = {"col_0": "date", "col_1": "description", "col_2": "debit", "col_3": "credit"}
    fields["col_4"] = "-"
    status, _, headers = post_form(op, jar, map_url, fields)
    assert status == 302 and headers["Location"].endswith("/preview/")

    status, html, _ = call(op, headers["Location"])
    assert status == 200 and "Review your import" in html
    assert "01/10/2026" in html and "SALARY FAKECORP PVT LTD" in html
    assert "₹85,000" in html and "Credit (money in)" in html
    assert "Nothing has been saved yet" in html
