"""T-118: edit name, age, salary, CTC and optionally replace the slip."""

from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from apps.documents.models import Document
from apps.documents.services import slip_path
from apps.privacy.models import AuditEvent
from apps.profiles.models import Profile
from tests.unit.conftest_onboarding import PNG_1X1, pdf_bytes, upload
from tests.unit.privacy.helpers import User, seed_user

pytestmark = pytest.mark.django_db

URL = "profiles:edit"
GOOD = {"name": "New Name", "age": "41", "salary": "1,10,000", "ctc": "15,00,000"}


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def signed_in(user):
    client = Client()
    client.force_login(user)
    return client


def test_account_page_links_to_edit():
    user = seed_user()
    html = signed_in(user).get(reverse("privacy:account")).content.decode()
    assert reverse(URL) in html


def test_get_prefills_current_values():
    user = seed_user()
    page = signed_in(user).get(reverse(URL))
    assert page.status_code == 200
    html = page.content.decode()
    assert 'value="Seed User"' in html and 'value="30"' in html and 'value="85000"' in html


def test_valid_edit_saves_with_indian_commas():
    user = seed_user()
    resp = signed_in(user).post(reverse(URL), GOOD)
    assert resp.status_code == 302
    p = Profile.objects.for_user(user).get()
    assert (p.name, p.age) == ("New Name", 41)
    assert p.monthly_take_home == Decimal("110000.00") and p.annual_ctc == Decimal("1500000.00")


@pytest.mark.parametrize(
    "field,value",
    [
        ("age", "101"),
        ("age", "abc"),
        ("salary", "0"),
        ("salary", "-5"),
        ("ctc", ""),
        ("name", "   "),
    ],
)
def test_invalid_input_saves_nothing(field, value):
    user = seed_user()
    resp = signed_in(user).post(reverse(URL), {**GOOD, field: value})
    assert resp.status_code == 400
    p = Profile.objects.for_user(user).get()
    assert (p.name, p.age) == ("Seed User", 30)
    assert p.monthly_take_home == Decimal("85000.00")
    assert not AuditEvent.objects.filter(action="profile_edit").exists()


def test_under_18_refused_saves_nothing_and_stores_no_file(media):
    user = seed_user()
    before = Document.objects.for_user(user).count()
    resp = signed_in(user).post(
        reverse(URL), {**GOOD, "age": "17", "slip": upload("s.png", PNG_1X1)}
    )
    assert resp.status_code == 400
    assert "18 or older" in resp.content.decode()
    p = Profile.objects.for_user(user).get()
    assert (p.name, p.age) == ("Seed User", 30)
    assert Document.objects.for_user(user).count() == before
    assert not AuditEvent.objects.filter(action="profile_edit").exists()


def test_ctc_warning_does_not_block_and_adds_message():
    user = seed_user()
    client = signed_in(user)
    resp = client.post(reverse(URL), {**GOOD, "salary": "100000", "ctc": "500000"}, follow=True)
    assert Profile.objects.for_user(user).get().annual_ctc == Decimal("500000.00")
    assert "looks low" in resp.content.decode()


def test_audit_event_has_no_amounts_or_names():
    user = seed_user()
    signed_in(user).post(reverse(URL), GOOD)
    ev = AuditEvent.objects.get(action="profile_edit")
    profile = Profile.objects.for_user(user).get()
    assert ev.user_id == user.pk and ev.object_type.startswith("Profile")
    assert ev.object_id == str(profile.pk)
    text = f"{ev.action} {ev.object_type}"
    for secret in ("110000", "1500000", "New Name", "Seed User"):
        assert secret not in text


def test_audit_event_names_changed_fields_only(media):
    user = seed_user(with_staged_file=False)
    client = signed_in(user)
    client.post(reverse(URL), {**GOOD, "age": Profile.objects.for_user(user).get().age})
    ev = AuditEvent.objects.filter(action="profile_edit").latest("at")
    kind, _, fields = ev.object_type.partition(":")
    names = set(fields.split(","))
    assert kind == "Profile" and "name" in names and names <= {"name", "age", "salary", "ctc"}
    assert "age" not in names
    client.post(reverse(URL), {**GOOD, "slip": upload("n.pdf", pdf_bytes())})
    ev = AuditEvent.objects.filter(action="profile_edit").latest("at")
    assert ev.object_type.endswith(",slip")
    assert "New Name" not in ev.object_type and "110000" not in ev.object_type


def test_edit_page_tells_js_user_the_slip_is_kept():
    user = seed_user()
    html = signed_in(user).get(reverse(URL)).content.decode()
    assert 'data-keep-note="Your current slip is kept if you save now."' in html


def test_amounts_not_logged(caplog):
    user = seed_user()
    with caplog.at_level("DEBUG"):
        signed_in(user).post(reverse(URL), GOOD)
    text = caplog.text
    assert "110000" not in text and "1500000" not in text and "1,10,000" not in text


def test_isolation_cannot_touch_other_users_profile():
    a = seed_user("a@example.com")
    b = seed_user("b@example.com")
    signed_in(a).post(reverse(URL), GOOD)
    other = Profile.objects.for_user(b).get()
    assert other.name == "Seed User" and other.age == 30
    assert Profile.objects.for_user(a).get().name == "New Name"


def test_requires_login_and_profile():
    assert Client().get(reverse(URL)).status_code == 302
    user = User.objects.create_user("noprof@example.com", "correct horse battery staple")
    from apps.profiles.models import record_consent

    record_consent(user)
    resp = signed_in(user).get(reverse(URL))
    assert resp.status_code == 302 and resp["Location"] == reverse("profiles:step1")


def test_replace_slip_deletes_old_file_and_row(media):
    user = seed_user(with_staged_file=False)
    old = Document.objects.for_user(user).get(kind=Document.SALARY_SLIP)
    old_path = slip_path(old.storage_key)
    assert old_path.exists()
    resp = signed_in(user).post(reverse(URL), {**GOOD, "slip": upload("n.pdf", pdf_bytes())})
    assert resp.status_code == 302
    assert not old_path.exists()
    docs = Document.objects.for_user(user).filter(kind=Document.SALARY_SLIP)
    assert docs.count() == 1 and docs.get().pk != old.pk
    assert slip_path(docs.get().storage_key).exists()


def test_no_slip_keeps_existing_slip():
    user = seed_user(with_staged_file=False)
    old = Document.objects.for_user(user).get(kind=Document.SALARY_SLIP)
    signed_in(user).post(reverse(URL), GOOD)
    assert slip_path(old.storage_key).exists()
    assert Document.objects.for_user(user).filter(pk=old.pk).exists()


def test_bad_slip_rejected_nothing_saved_old_kept():
    user = seed_user(with_staged_file=False)
    old = Document.objects.for_user(user).get(kind=Document.SALARY_SLIP)
    resp = signed_in(user).post(reverse(URL), {**GOOD, "slip": upload("x.exe", b"MZ" + b"\0" * 50)})
    assert resp.status_code == 400
    assert Profile.objects.for_user(user).get().name == "Seed User"
    assert slip_path(old.storage_key).exists()


def test_no_inline_script_on_edit_page():
    user = seed_user()
    html = signed_in(user).get(reverse(URL)).content.decode()
    assert "<script>" not in html and "onclick=" not in html
