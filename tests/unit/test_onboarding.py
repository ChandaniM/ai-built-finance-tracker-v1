"""T-023, T-024, T-026, T-027: step 1 form, under-18 refusal, slip save, step 2 resume."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.documents.models import Document
from apps.profiles.models import Profile, get_profile, record_consent
from tests.unit.conftest_onboarding import PNG_1X1, VALID, pdf_bytes, upload

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
MB = 1024 * 1024
STEP1 = "profiles:step1"
STEP2 = "profiles:step2"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def files_on_disk(root):
    return [p for p in root.rglob("*") if p.is_file()] if root.exists() else []


def counts():
    """Rows across ALL users (unscoped on purpose: proves nothing was written anywhere)."""
    return (
        Profile.objects.unscoped().count(),
        Document.objects.unscoped().count(),
    )


@pytest.fixture
def user():
    u = User.objects.create_user("asha@example.com", PW)
    record_consent(u)
    return u


@pytest.fixture
def client(user):
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    return c


def post(client, data=None, slip="default", url=None):
    url = url or reverse(STEP1)
    client.get(url)
    body = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value, **(data or VALID)}
    if slip == "default":
        slip = upload("payslip.pdf", pdf_bytes(2 * MB), "application/pdf")
    if slip is not None:
        body["slip"] = slip
    return client.post(url, body)


def act(client, action):
    """POST a step 2 button (skip / finish) with a valid CSRF token."""
    client.get(reverse(STEP2))
    token = client.cookies["csrftoken"].value
    return client.post(reverse(STEP2), {"csrfmiddlewaretoken": token, "action": action})


# ---------- T-023: page, labels, errors ----------
def test_step1_page_has_labelled_fields_and_prototype_copy(client):
    html = client.get(reverse(STEP1)).content.decode()
    for label in ("Full name", "Age", "Monthly take-home salary", "Annual CTC", "Salary slip"):
        assert f">{label}</label>" in html
    assert "About you" in html and "Save and continue" in html
    assert 'enctype="multipart/form-data"' in html
    assert "PDF, JPG or PNG, up to 10 MB" in html
    assert "<aside" not in html  # flat shell like the consent screen


def test_empty_submit_shows_error_summary_with_five_items_and_inline_errors(client):
    r = post(client, {"name": "", "age": "", "salary": "", "ctc": ""}, slip=None)
    html = r.content.decode()
    assert r.status_code == 400
    assert "5 things to fix before you continue" in html
    for msg in (
        "Enter your full name.",
        "Enter your age.",
        "Enter your monthly salary.",
        "Enter your annual CTC.",
        "Add your salary slip (PDF, JPG or PNG).",
    ):
        assert msg in html
    assert 'id="errsum"' in html and 'aria-invalid="true"' in html
    assert counts() == (0, 0)


@pytest.mark.parametrize(
    ("field", "value", "msg"),
    [
        ("age", "abc", "Age must be a whole number, like 28."),
        ("age", "101", "Age can be 100 at most."),
        ("salary", "0", "Monthly salary must be more than zero."),
        ("salary", "-100", "Monthly salary must be more than zero."),
        ("salary", "lots", "Monthly salary must be a number, like 85000."),
        ("ctc", "0", "Annual CTC must be more than zero."),
    ],
)
def test_field_errors_keep_other_values_and_save_nothing(client, field, value, msg, media):
    r = post(client, {**VALID, field: value})
    html = r.content.decode()
    assert r.status_code == 400 and msg in html
    assert 'value="Asha Rao"' in html  # other fields are kept
    assert counts() == (0, 0) and files_on_disk(media) == []


def test_ctc_warning_shown_server_side_with_indian_commas_and_does_not_block(client):
    data = {**VALID, "salary": "85,000", "ctc": "9,00,000"}
    bad = post(client, {**data, "name": ""})  # re-rendered with another error, warning visible
    html = bad.content.decode()
    assert "CTC looks low for this salary" in html
    assert "12 × your monthly salary is ₹10,20,000, but CTC is ₹9,00,000" in html
    assert 'id="ctc-warning" hidden' not in html
    ok = post(client, data)  # warning does not block the save
    assert ok.status_code == 302 and ok.url == reverse(STEP2)
    p = get_profile(Profile.objects.unscoped().first().user)
    assert p.annual_ctc == Decimal("900000.00")


def test_warning_absent_on_empty_get_and_hidden_rule_wins_over_callout_display(client):
    from pathlib import Path

    from django.conf import settings

    html = client.get(reverse(STEP1)).content.decode()
    assert 'id="ctc-warning"' in html and 'id="ctc-warning" hidden>' in html
    assert "12 × your monthly salary" not in html  # no warning text rendered
    assert 'id="ctc-warning-text"></span>' in html
    # the Owner-reported bug: .alert{display:flex} overrode [hidden]; the fix must stay
    css = (Path(settings.BASE_DIR) / "static/css/app.css").read_text()
    assert "[hidden] { display: none !important; }" in css
    assert "css/app.css" in html


@pytest.mark.parametrize(
    ("salary", "ctc", "shown"),
    [
        ("", "", False),
        ("85,000", "", False),
        ("", "9,00,000", False),
        ("abc", "9,00,000", False),
        ("85,000", "13,20,000", False),
        ("85,000", "10,20,000", False),  # exactly 12x: not below
        ("85,000", "9,00,000", True),
    ],
)
def test_warning_only_when_both_valid_and_ctc_low(client, salary, ctc, shown):
    html = post(client, {**VALID, "name": "", "salary": salary, "ctc": ctc}).content.decode()
    assert ("12 × your monthly salary is" in html) is shown
    assert ('id="ctc-warning" hidden>' in html) is not shown


def test_no_warning_when_ctc_is_enough(client):
    html = post(client, {**VALID, "name": ""}).content.decode()
    assert 'id="ctc-warning" hidden' in html


def test_ctc_message_appears_on_step2_after_save(client):
    post(client, {**VALID, "ctc": "9,00,000"})
    html = client.get(reverse(STEP2)).content.decode()
    assert "annual CTC looks low" in html


# ---------- T-024: under 18 saves nothing ----------
@pytest.mark.parametrize("age", ["17", "0", "1"])
def test_under_18_saves_zero_rows_and_zero_files(client, media, age):
    r = post(client, {**VALID, "age": age})
    html = r.content.decode()
    assert r.status_code == 200
    assert "You must be 18 or older" in html
    assert "Nothing you entered has been saved" in html
    assert counts() == (0, 0)
    assert files_on_disk(media) == []
    assert not media.exists() or list(media.iterdir()) == []
    assert "Asha Rao" not in html  # form values not echoed back (cleared)


def test_under_18_with_bad_other_fields_and_a_file_still_stores_nothing(client, media):
    exe = upload("evil.exe", b"MZ" + b"\x00" * 100)
    r = post(client, {"name": "", "age": "17", "salary": "x", "ctc": "-1"}, slip=exe)
    assert "Nothing you entered has been saved" in r.content.decode()
    assert counts() == (0, 0) and files_on_disk(media) == []


def test_under_18_leaves_no_draft_in_session(client, user):
    before = dict(client.session.items())
    post(client, {**VALID, "age": "17", "name": "Tiny Person"})
    after = dict(client.session.items())
    assert "Tiny Person" not in str(after)
    assert {k for k in after if k not in before} <= {"last_activity"}
    assert get_profile(user) is None


def test_after_refusal_user_can_retry_with_valid_age(client):
    post(client, {**VALID, "age": "17"})
    r = post(client)
    assert r.status_code == 302 and counts() == (1, 1)


def test_age_18_is_accepted(client):
    assert post(client, {**VALID, "age": "18"}).status_code == 302


# ---------- T-025 / T-026: slip errors and valid save ----------
def test_valid_2mb_pdf_saves_profile_and_slip_and_moves_to_step2(client, media, user):
    r = post(client)
    assert r.status_code == 302 and r.url == reverse(STEP2)
    p = get_profile(user)
    assert (p.name, p.age) == ("Asha Rao", 28)
    assert p.monthly_take_home == Decimal("85000.00")
    assert p.annual_ctc == Decimal("1320000.00")  # "13,20,000" parsed correctly
    assert p.onboarding_step == Profile.STEP1_SAVED
    doc = Document.objects.for_user(user).get()
    assert doc.kind == "salary_slip" and doc.mime == "application/pdf"
    assert doc.size_bytes == 2 * MB
    assert len(files_on_disk(media)) == 1
    assert client.get(reverse("documents:download", args=[doc.id])).status_code == 200


def test_png_slip_accepted(client):
    r = post(client, slip=upload("scan.png", PNG_1X1))
    assert r.status_code == 302


def test_exe_rejected_with_reason_and_nothing_stored(client, media):
    r = post(client, slip=upload("setup.exe", b"MZ\x90\x00" + b"\x00" * 500))
    html = r.content.decode()
    assert r.status_code == 400
    assert "That file is not a PDF, JPG or PNG. Only those three are accepted." in html
    assert "Choose the file again." in html
    assert counts() == (0, 0) and files_on_disk(media) == []


def test_25mb_file_rejected_and_nothing_stored(client, media):
    r = post(client, slip=upload("big.pdf", pdf_bytes(25 * MB)))
    html = r.content.decode()
    # Since the request-size middleware (2026-12-01) a 25 MB request gets the friendly 413 page
    # before the body is read; the in-view 25.0 MB message still covers files between 10 MB and
    # the bound (see test_upload_size_limit.py).
    assert r.status_code == 413 and "That file is too large" in html and "10 MB" in html
    assert counts() == (0, 0) and files_on_disk(media) == []


def test_exe_renamed_to_pdf_still_rejected(client, media):
    r = post(client, slip=upload("slip.pdf", b"MZ\x90\x00" + b"\x00" * 500, "application/pdf"))
    assert r.status_code == 400 and counts() == (0, 0) and files_on_disk(media) == []


def test_slip_is_required(client):
    r = post(client, slip=None)
    assert r.status_code == 400 and "Add your salary slip" in r.content.decode()
    assert counts() == (0, 0)


def test_csrf_required(user):
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    r = c.post(reverse(STEP1), {**VALID, "slip": upload("s.pdf", pdf_bytes())})
    assert r.status_code == 403 and counts() == (0, 0)


def test_step1_needs_login_and_consent():
    r = Client().get(reverse(STEP1))
    assert r.status_code == 302 and "/accounts/login/" in r.url
    u = User.objects.create_user("noc@example.com", PW)
    c = Client()
    c.force_login(u)
    r = c.get(reverse(STEP1))
    assert r.status_code == 302 and r.url == reverse("profiles:consent")
    assert counts() == (0, 0)


def test_resubmitting_step1_after_save_does_not_duplicate(client, media):
    post(client)
    r = post(client)  # GET redirects to step 2; POST to step 1 too
    assert r.status_code == 302 and r.url == reverse(STEP2)
    assert counts() == (1, 1) and len(files_on_disk(media)) == 1


# ---------- isolation ----------
def test_user_b_cannot_see_user_a_profile_or_slip(client, user):
    post(client)
    doc = Document.objects.for_user(user).get()
    b = User.objects.create_user("bob@example.com", PW)
    record_consent(b)
    cb = Client()
    cb.force_login(b)
    assert get_profile(b) is None
    assert cb.get(reverse("documents:download", args=[doc.id])).status_code == 404
    # B's own step 1 does not show A's data
    assert "Asha Rao" not in cb.get(reverse(STEP1)).content.decode()
    # B at step 2 has no profile, so is sent to step 1 (A's profile is not used)
    assert cb.get(reverse(STEP2)).url == reverse(STEP1)


# ---------- T-027: step 2 hub, skip and resume ----------
def test_home_sends_new_user_to_step1_and_saved_user_to_hub(client):
    assert client.get("/").url == reverse(STEP1)
    post(client)
    assert client.get("/").url == reverse(STEP2)  # step 1 saved, step 2 not left: resume at hub


def test_hub_content_and_live_upload_links(client):
    post(client)
    html = client.get(reverse(STEP2)).content.decode()
    assert "Add your data" in html and "Step 1 saved" in html
    assert "Skip for now" in html and "Go to dashboard" in html
    assert "Available in a later update" not in html  # features exist now (audit row 23)
    assert html.count('href="/imports/"') >= 3  # bank, SIP, stock rows link to Imports
    assert f'href="{reverse("ledger:index")}"' in html  # cash expense link
    assert 'aria-disabled="true"' not in html


def test_skip_keeps_progress_then_home_shows_banner_and_finish_setup_returns(client, user):
    post(client)
    r = act(client, "skip")
    assert r.status_code == 302 and r.url == "/"
    assert get_profile(user).onboarding_step == Profile.STEP2_SKIPPED
    home = client.get("/")
    assert home.status_code == 200
    html = home.content.decode()
    assert "You skipped step 2" in html and "Finish setup" in html
    assert reverse(STEP2) in html
    assert client.get(reverse(STEP2)).status_code == 200  # hub reachable again


def test_progress_survives_a_new_login(user):
    c1 = Client()
    c1.force_login(user)
    c1.get(reverse(STEP1))
    c1.post(reverse(STEP1), {**VALID, "slip": upload("s.pdf", pdf_bytes())})
    c1.post(reverse(STEP2), {"action": "skip"})
    c2 = Client()  # a fresh session, as after sign-out and sign-in
    c2.force_login(user)
    assert c2.get(reverse(STEP1)).url == reverse(STEP2)  # step 1 is not asked again
    assert "You skipped step 2" in c2.get("/").content.decode()


def test_finish_marks_done_and_hides_banner(client, user):
    post(client)
    act(client, "finish")
    assert get_profile(user).onboarding_step == Profile.STEP2_DONE
    assert "You skipped step 2" not in client.get("/").content.decode()


def test_skip_after_finish_does_not_lower_progress(client, user):
    post(client)
    act(client, "finish")
    act(client, "skip")
    assert get_profile(user).onboarding_step == Profile.STEP2_DONE
