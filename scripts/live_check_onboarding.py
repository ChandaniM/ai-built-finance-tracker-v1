"""Live check run INSIDE the app container (T-023..T-027):

    docker compose exec -T app sh -c 'cd /app/src && python -' < scripts/live_check_onboarding.py

Talks to the running gunicorn on 127.0.0.1:8000 and counts rows/files with the Django ORM.
Creates throwaway accounts in the local dev database. Prints no passwords or tokens.
"""

import http.cookiejar
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
django.setup()

from django.conf import settings  # noqa: E402

from apps.documents.models import Document  # noqa: E402
from apps.profiles.models import Profile  # noqa: E402

APP = "http://127.0.0.1:8000"
PW = "live-check-" + uuid.uuid4().hex  # throwaway, never printed
MB = 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def call(op, url, body=None, headers=None):
    req = urllib.request.Request(APP + url, data=body, headers=headers or {})  # noqa: S310
    try:
        r = op.open(req, timeout=30)
    except urllib.error.HTTPError as e:
        r = e
    return r.getcode(), r.read().decode(), r.headers


def session():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), NoRedirect), jar


def token(jar):
    return next(c.value for c in jar if c.name == "csrftoken")


def form(op, jar, url, data):
    call(op, url)
    data = {**data, "csrfmiddlewaretoken": token(jar)}
    return call(op, url, urllib.parse.urlencode(data).encode())


def multipart(op, jar, url, fields, filename, content):
    call(op, url)
    b = "----live" + uuid.uuid4().hex
    body = b""
    for k, v in {**fields, "csrfmiddlewaretoken": token(jar)}.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += (
        (
            f'--{b}\r\nContent-Disposition: form-data; name="slip"; filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode()
        + content
        + b"\r\n"
    )
    body += f"--{b}--\r\n".encode()
    return call(op, url, body, {"Content-Type": f"multipart/form-data; boundary={b}"})


def new_user():
    op, jar = session()
    email = f"livecheck-{uuid.uuid4().hex[:8]}@example.test"
    form(op, jar, "/accounts/signup/", {"email": email, "password": PW})
    form(op, jar, "/consent/", {"consent": "on"})
    return op, jar, email


def media_files():
    root = Path(settings.MEDIA_ROOT)
    return sorted(p for p in root.rglob("*") if p.is_file()) if root.exists() else []


def counts(email=None):
    from django.contrib.auth import get_user_model

    u = get_user_model().objects.get(email=email)
    return (
        Profile.objects.for_user(u).count(),
        Document.objects.for_user(u).count(),
    )


VALID = {"name": "Live Check", "age": "28", "salary": "85,000", "ctc": "13,20,000"}
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
print("MEDIA_ROOT =", settings.MEDIA_ROOT)

# 1. step 1 page
op, jar, email = new_user()
s, html, _ = call(op, "/onboarding/step-1/")
print("1 step1 page:", s, "About you" in html, "Save and continue" in html)

# 2. .exe rejected, nothing stored
files0 = len(media_files())
s, html, _ = multipart(
    op, jar, "/onboarding/step-1/", VALID, "setup.exe", b"MZ\x90\x00" + b"\0" * 300
)
print(
    "2 exe:",
    s,
    "not a PDF, JPG or PNG" in html,
    "rows(profile,doc)=",
    counts(email),
    "new files=",
    len(media_files()) - files0,
)

# 3. 25 MB rejected
s, html, _ = multipart(op, jar, "/onboarding/step-1/", VALID, "big.pdf", PDF + b"\n" * (25 * MB))
print(
    "3 25MB:",
    s,
    "The limit is 10 MB" in html,
    "rows=",
    counts(email),
    "new files=",
    len(media_files()) - files0,
)

# 4. valid 2 MB PDF
pdf = PDF + b"\n" * (2 * MB - len(PDF))
s, _, h = multipart(op, jar, "/onboarding/step-1/", VALID, "payslip.pdf", pdf)
print(
    "4 valid 2MB pdf:",
    s,
    h.get("Location"),
    "rows=",
    counts(email),
    "new files=",
    len(media_files()) - files0,
)
s, html, _ = call(op, "/onboarding/step-2/")
print("  step2 hub:", s, "Skip for now" in html)
doc = Document.objects.unscoped().filter(user__email=email).get()
s, body, h = call(op, f"/documents/{doc.id}/")
print("  own download:", s, h.get("Content-Type"), h.get("X-Content-Type-Options"))
op2, jar2, email2 = new_user()
s, _, _ = call(op2, f"/documents/{doc.id}/")
print("  other user download:", s)
print("  anonymous download:", call(session()[0], f"/documents/{doc.id}/")[0])
print("  /media/ url:", call(op, f"/media/slips/{doc.storage_key}")[0])

# 5. skip and resume
s, _, h = form(op, jar, "/onboarding/step-2/", {"action": "skip"})
print("5 skip:", s, h.get("Location"))
s, html, _ = call(op, "/")
print("  home banner:", s, "You skipped step 2" in html, "Finish setup" in html)

# 6. age 17 saves nothing
op3, jar3, email3 = new_user()
before_files = len(media_files())
before_all = (Profile.objects.unscoped().count(), Document.objects.unscoped().count())
s, html, _ = multipart(op3, jar3, "/onboarding/step-1/", {**VALID, "age": "17"}, "payslip.pdf", pdf)
after_all = (Profile.objects.unscoped().count(), Document.objects.unscoped().count())
print(
    "6 age 17:",
    s,
    "Nothing you entered has been saved" in html,
    "rows for this user=",
    counts(email3),
    "global rows before/after=",
    before_all,
    after_all,
    "files before/after=",
    before_files,
    len(media_files()),
)
