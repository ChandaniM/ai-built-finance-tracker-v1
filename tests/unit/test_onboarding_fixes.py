"""Sprint 2 fix round 1: S2-1 drop zone, S2-2 text, S2-3 header, S2-4 fonts, S2-5 input kept."""
# ruff: noqa: F811, F401  (pytest fixtures imported from test_onboarding)

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.staticfiles import finders
from django.urls import reverse

from tests.unit.conftest_onboarding import VALID, upload
from tests.unit.test_onboarding import (  # noqa: F401  (fixtures reused)
    MB,
    STEP1,
    STEP2,
    client,
    counts,
    media,
    post,
    user,
)

pytestmark = pytest.mark.django_db


def step1_html(client):
    return client.get(reverse(STEP1)).content.decode()


# ---------- S2-1: drop zone ----------
def test_drop_zone_markup_matches_prototype_copy(client):
    html = step1_html(client)
    assert 'id="slip-drop"' in html
    assert "Drop your salary slip here" in html
    assert "or choose a file" in html and "PDF, JPG, PNG" in html and "max 10 MB" in html
    label = r'<label class="btn btn--secondary drop-btn" for="slip">Choose file</label>'
    assert re.search(label, html)
    assert 'data-max-bytes="10485760"' in html


def test_drop_zone_is_labelled_and_keyboard_reachable(client):
    html = step1_html(client)
    inp = re.search(r'<input class="native" type="file"[^>]*>', html).group(0)
    assert 'id="slip"' in inp and 'name="slip"' in inp
    assert 'aria-describedby="slip-h"' in inp
    assert 'tabindex="-1"' not in inp  # stays in the tab order
    assert '<label for="slip">Salary slip</label>' in html
    assert 'id="slip-chip"' in html and 'id="slip-remove"' in html  # name, size, remove
    assert 'id="slip-ce" role="alert" hidden' in html  # client-side hint region


def test_drop_zone_works_without_js_native_input_is_not_hidden_in_markup(client):
    html = step1_html(client)
    assert 'class="drop" id="slip-drop"' in html  # .enhanced is added only by slip.js
    assert "enhanced" not in html
    css = Path(finders.find("css/app.css")).read_text()
    assert '.drop.enhanced input[type="file"]' in css  # the hiding rule needs the JS class
    assert not re.search(r'^\.drop input\[type="file"\] \{[^}]*(clip|display: none)', css, re.M)


def test_server_error_is_tied_to_the_input_with_aria_describedby(client):
    r = post(client, slip=upload("setup.exe", b"MZ\x90\x00" + b"\x00" * 500))
    html = r.content.decode()
    inp = re.search(r'<input class="native" type="file"[^>]*>', html).group(0)
    assert 'aria-describedby="slip-h slip-e"' in inp and 'aria-invalid="true"' in inp
    assert 'id="slip-e"' in html


def test_slip_js_serves_hints_only_and_server_checks_unchanged(client, media):
    js = Path(finders.find("js/slip.js")).read_text()
    assert "slip-ce" in js and "aria-describedby" in js and "dragover" in js and "drop" in js
    assert "preventDefault" in js and "submit" not in js  # never blocks the form post
    # server still rejects every bad file regardless of what the client allowed
    for name, body in (("a.exe", b"MZ\x90\x00" + b"\x00" * 99), ("e.pdf", b"")):
        r = post(client, slip=upload(name, body))
        assert r.status_code == 400
    r = post(client, slip=upload("big.pdf", b"%PDF-1.4\n" + b"0" * (10 * MB + 1)))
    assert r.status_code == 400 and counts() == (0, 0)


def test_slip_js_is_served_and_referenced(client):
    assert "js/slip.js" in step1_html(client)
    assert finders.find("js/slip.js")


# ---------- S2-2: missing-file text ----------
def test_missing_file_error_is_only_the_plain_sentence(client):
    html = post(client, slip=None).content.decode()
    assert "Add your salary slip (PDF, JPG or PNG)." in html
    assert "Choose the file again" not in html
    assert "Nothing was stored" not in html


# ---------- S2-5: input kept after a validation error ----------
def test_file_problem_keeps_text_fields_and_says_choose_again(client, media):
    r = post(client, slip=upload("setup.exe", b"MZ\x90\x00" + b"\x00" * 500))
    html = r.content.decode()
    assert r.status_code == 400
    for v in ("Asha Rao", VALID["age"], VALID["salary"], VALID["ctc"]):
        assert f'value="{v}"' in html
    assert "Choose the file again." in html
    assert counts() == (0, 0)


def test_other_field_error_with_good_file_does_not_say_choose_again(client):
    r = post(client, {**VALID, "age": "abc"})
    html = r.content.decode()
    assert r.status_code == 400 and 'value="Asha Rao"' in html
    assert "Choose the file again" not in html
    assert 'id="slip-e"' not in html  # the file was fine, so no file error is shown
    # but the browser cleared the file, so the short info note is shown
    assert "For security, your browser clears the chosen file. Please choose it again." in html


def test_clear_file_note_is_absent_on_first_load_and_when_no_file_was_sent(client):
    note = "your browser clears the chosen file"
    assert note not in step1_html(client)
    assert note not in post(client, slip=None).content.decode()
    refused = post(client, slip=upload("setup.exe", b"MZ\x90\x00" + b"\x00" * 99))
    # S2-7: the server already says "Choose the file again", so the info note is NOT repeated
    assert note not in refused.content.decode()
    assert "Please choose it again" not in refused.content.decode()


def test_under_18_still_echoes_nothing(client):
    html = post(client, {**VALID, "age": "17"}).content.decode()
    assert "Asha Rao" not in html and "Nothing you entered has been saved" in html


# ---------- S2-3: header shows email and Sign out on onboarding pages ----------
@pytest.mark.parametrize("name", [STEP1, STEP2])
def test_onboarding_header_has_email_and_sign_out_without_sidebar(client, name):
    if name == STEP2:
        post(client)  # saves step 1 so the hub is reachable
    html = client.get(reverse(name), follow=True).content.decode()
    header = re.search(r'<header class="topbar.*?</header>', html, re.S).group(0)
    assert "asha@example.com" in header
    assert f'action="{reverse("accounts:logout")}"' in header and "Sign out</button>" in header
    assert "csrfmiddlewaretoken" in header
    assert "<aside" not in html


def test_sign_out_from_onboarding_header_logs_out(client):
    html = step1_html(client)
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html).group(1)
    r = client.post(reverse("accounts:logout"), {"csrfmiddlewaretoken": token})
    assert r.status_code == 302
    assert client.get(reverse(STEP1)).status_code == 302  # now anonymous: redirected to login


def test_sidebar_pages_do_not_get_the_header_sign_out(client, user):
    from tests.unit.conftest_onboarding import complete_onboarding

    complete_onboarding(user)
    header = re.search(r'<header class="topbar.*?</header>', client.get("/").content.decode(), re.S)
    assert 'class="who"' not in header.group(0)


# ---------- S2-4: self-hosted fonts ----------
FONT_FILES = [
    "manrope-var-latin.woff2",
    "manrope-var-latin-ext.woff2",
    "ibm-plex-mono-400-latin.woff2",
    "ibm-plex-mono-400-latin-ext.woff2",
    "ibm-plex-mono-500-latin.woff2",
    "ibm-plex-mono-500-latin-ext.woff2",
]


@pytest.mark.parametrize("name", FONT_FILES)
def test_font_files_exist_and_are_real_woff2(name):
    path = finders.find(f"fonts/{name}")
    assert path, name
    data = Path(path).read_bytes()
    assert data[:4] == b"wOF2" and len(data) > 5000


def test_licence_texts_are_shipped_with_the_fonts():
    for name in ("OFL-Manrope.txt", "OFL-IBM-Plex.txt"):
        text = Path(finders.find(f"fonts/{name}")).read_text()
        assert "SIL OPEN FONT LICENSE Version 1.1" in text.upper().replace("\n", " ") or (
            "Open Font License" in text
        )


def test_font_face_rules_use_swap_and_point_at_real_files():
    css_path = Path(finders.find("css/fonts.css"))
    css = css_path.read_text()
    faces = css.count("@font-face")
    assert faces == 6 and css.count("font-display: swap;") == faces
    for family in ("Manrope", "IBM Plex Mono"):
        assert f'font-family: "{family}"' in css
    for rel in re.findall(r'url\("([^"]+)"\)', css):
        assert (css_path.parent / rel).resolve().is_file(), rel


def test_pages_link_fonts_css():
    from django.template.loader import render_to_string

    for tpl in ("base.html", "base_auth.html"):
        assert "css/fonts.css" in Path(settings.BASE_DIR, "templates", tpl).read_text()
    assert render_to_string("profiles/consent.html", {"flat": True, "notice_version": "x"})
