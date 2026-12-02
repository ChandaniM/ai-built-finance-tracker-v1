"""Live check of onboarding step 1 against the running app container (T-023 to T-027).

Runs only when LIVE_APP_URL is set (compose `test` service). One throwaway account per test in
the live dev database (local only). Row and file counts are checked separately inside the app
container (see the dev report); here we check what a browser would see.
"""

import http.cookiejar
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid

import pytest

APP = os.environ.get("LIVE_APP_URL")
pytestmark = pytest.mark.skipif(not APP, reason="LIVE_APP_URL not set")
PW = "correct horse battery staple"
MB = 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def new_session():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect), jar


def call(op, url, body=None, headers=None):
    req = urllib.request.Request(APP + url, data=body, headers=headers or {})
    try:
        r = op.open(req, timeout=20)
    except urllib.error.HTTPError as e:
        r = e
    return r.status if hasattr(r, "status") else r.code, r.read().decode(), r.headers


def csrf(jar):
    return next(c.value for c in jar if c.name == "csrftoken")


def post_form(op, jar, url, data):
    call(op, url)
    body = urllib.parse.urlencode({**data, "csrfmiddlewaretoken": csrf(jar)}).encode()
    return call(op, url, body)


def post_multipart(op, jar, url, fields, filename, content):
    call(op, url)
    boundary = "----ft" + uuid.uuid4().hex
    parts = []
    for k, v in {**fields, "csrfmiddlewaretoken": csrf(jar)}.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n')
    body = "".join(parts).encode()
    if filename:
        disp = f'Content-Disposition: form-data; name="slip"; filename="{filename}"'
        body += (
            (f"--{boundary}\r\n{disp}\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
            + content
            + b"\r\n"
        )
    body += f"--{boundary}--\r\n".encode()
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    return call(op, url, body, headers)


def signed_in_consented():
    op, jar = new_session()
    email = f"live-{uuid.uuid4().hex[:8]}@example.test"
    post_form(op, jar, "/accounts/signup/", {"email": email, "password": PW})
    post_form(op, jar, "/accounts/login/", {"username": email, "password": PW})  # T-108
    post_form(op, jar, "/consent/", {"consent": "on"})
    return op, jar


VALID = {"name": "Live Tester", "age": "28", "salary": "85,000", "ctc": "13,20,000"}
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def test_step1_page_renders():
    op, _ = signed_in_consented()
    status, html, _ = call(op, "/onboarding/step-1/")
    assert status == 200 and "About you" in html and "/static/js/step1.js" in html


def test_valid_2mb_pdf_moves_to_step2():
    op, jar = signed_in_consented()
    pdf = PDF + b"\n" * (2 * MB - len(PDF))
    status, _, headers = post_multipart(op, jar, "/onboarding/step-1/", VALID, "payslip.pdf", pdf)
    assert status == 302 and headers["Location"] == "/onboarding/step-2/"
    status, html, _ = call(op, "/onboarding/step-2/")
    assert status == 200 and "Skip for now" in html


def test_exe_rejected():
    op, jar = signed_in_consented()
    status, html, _ = post_multipart(
        op, jar, "/onboarding/step-1/", VALID, "setup.exe", b"MZ\x90\x00" + b"\x00" * 300
    )
    assert status == 400 and "not a PDF, JPG or PNG" in html
    assert call(op, "/onboarding/step-2/")[0] == 302  # still no profile: sent back to step 1


def test_age_17_refused_and_user_still_at_step_1():
    op, jar = signed_in_consented()
    status, html, _ = post_multipart(
        op, jar, "/onboarding/step-1/", {**VALID, "age": "17"}, "payslip.pdf", PDF
    )
    assert status == 200 and "Nothing you entered has been saved" in html
    assert call(op, "/onboarding/step-2/")[0] == 302
    status, html, _ = call(op, "/onboarding/step-1/")
    assert status == 200 and 'value="Live Tester"' not in html
