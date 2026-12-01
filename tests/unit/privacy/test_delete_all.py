"""T-057 / T-058: delete-all removes every row and file, verifies it, then the account and its
sessions. A test media dir is used so "zero files" is a real check."""

from pathlib import Path

import pytest
from axes.models import AccessAttempt
from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core import signing
from django.test import Client
from django.urls import reverse

from apps.accounts.models import EmailVerificationToken
from apps.privacy import deletion
from apps.privacy.models import AuditEvent
from apps.profiles.models import record_consent
from tests.unit.privacy.helpers import PW, media_files, seed_user

User = get_user_model()
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def rows_for(user) -> int:
    return sum(t.rows(user).count() for t in deletion.targets())


def signed_in(user):
    client = Client()
    client.force_login(user)
    return client


def test_seed_really_creates_rows_and_files(media):
    user = seed_user()
    assert rows_for(user) >= 8  # consent, profile, category, 3 txns, batch, document
    assert len(media_files(media)) == 2  # slip + staged import file


def test_delete_data_leaves_zero_rows_and_zero_files(media):
    user = seed_user()
    other = seed_user("other@example.com")
    report = deletion.delete_data(user)
    assert (report.rows_remaining, report.files_remaining) == (0, 0)
    assert rows_for(user) == 0
    assert len(media_files(media)) == 2  # only the OTHER user's two files remain
    assert rows_for(other) >= 8
    assert User.objects.filter(pk=user.pk).exists()  # data only; account kept here


def test_delete_account_removes_user_rows_files(media):
    user = seed_user()
    pk, email = user.pk, user.email
    report = deletion.delete_account(user)
    assert (report.rows_remaining, report.files_remaining) == (0, 0)
    assert not User.objects.filter(pk=pk).exists()
    assert media_files(media) == []
    for model in apps.get_models():
        fields = {f.name for f in model._meta.get_fields()}
        if "user" in fields and model._meta.app_label != "auth":
            assert not model._base_manager.filter(user_id=pk).exists(), model.__name__
    assert not User.objects.filter(email=email).exists()


def test_login_no_longer_works_after_deletion():
    user = seed_user()
    deletion.delete_account(user)
    resp = Client().post(
        reverse("accounts:login"), {"username": "seed@example.com", "password": PW}
    )
    assert resp.status_code == 400  # form error, not a redirect to the app


def test_all_sessions_of_the_user_end_other_users_keep_theirs():
    user = seed_user()
    other = seed_user("other@example.com", with_staged_file=False)
    mine_a, mine_b, theirs = signed_in(user), signed_in(user), signed_in(other)
    assert Session.objects.count() == 3
    deletion.delete_account(user)
    assert Session.objects.count() == 1
    assert mine_a.get(reverse("privacy:account")).status_code == 302  # to sign-in
    assert mine_b.get("/").status_code == 302
    assert theirs.get(reverse("privacy:account")).status_code == 200


def test_view_requires_exact_word_and_deletes_nothing_otherwise(media):
    user = seed_user()
    client = signed_in(user)
    for word in ("", "delete", "DELETE ", "yes"):
        resp = client.post(reverse("privacy:delete_all"), {"confirm": word})
        assert resp.status_code == 400
        assert "Type DELETE exactly" in resp.content.decode()
    assert User.objects.filter(pk=user.pk).exists() and rows_for(user) >= 8
    assert len(media_files(media)) == 2


def test_view_deletes_everything_ends_session_and_shows_verified_screen(media):
    user = seed_user()
    pk = user.pk
    client = signed_in(user)
    resp = client.post(reverse("privacy:delete_all"), {"confirm": "DELETE"})
    assert resp.status_code == 302 and resp["Location"].startswith(reverse("privacy:deleted"))
    assert not User.objects.filter(pk=pk).exists() and media_files(media) == []
    page = client.get(resp["Location"])
    html = page.content.decode()
    assert page.status_code == 200
    assert "Your data has been deleted" in html and "Deletion verified at" in html
    assert 'Records found: <span class="num">0</span>' in html
    assert 'Files found: <span class="num">0</span>' in html
    assert "14 days" in html
    # the session is over: an app page now sends the browser to sign-in
    assert client.get(reverse("privacy:account")).status_code == 302


def test_get_confirm_page_does_not_delete_anything():
    user = seed_user()
    resp = signed_in(user).get(reverse("privacy:delete_all"))
    assert resp.status_code == 200 and "Type" in resp.content.decode()
    assert User.objects.filter(pk=user.pk).exists() and rows_for(user) >= 8


def test_anonymous_cannot_reach_confirm_or_delete():
    user = seed_user()
    for method in (Client().get, Client().post):
        resp = method(reverse("privacy:delete_all"), {"confirm": "DELETE"})
        assert resp.status_code == 302 and "/accounts/login/" in resp["Location"]
    assert User.objects.filter(pk=user.pk).exists()


def test_user_without_consent_can_delete_account_from_declined_page():
    user = User.objects.create_user("declined@example.com", PW)  # never consented
    client = signed_in(user)
    declined = client.get(reverse("profiles:declined")).content.decode()
    assert reverse("privacy:delete_all") in declined and "Delete this account" in declined
    resp = client.post(reverse("privacy:delete_all"), {"confirm": "DELETE"})
    assert resp.status_code == 302 and not User.objects.filter(pk=user.pk).exists()


def test_receipt_cannot_be_forged_and_expires():
    forged = Client().get(reverse("privacy:deleted") + "?r=nonsense")
    assert forged.status_code == 302 and "/accounts/login/" in forged["Location"]
    assert Client().get(reverse("privacy:deleted")).status_code == 302
    wrong_salt = signing.dumps({"rows": 0, "files": 0, "at": 1}, salt="other")
    assert Client().get(reverse("privacy:deleted") + f"?r={wrong_salt}").status_code == 302
    good = signing.dumps({"rows": 0, "files": 0, "at": 1}, salt="privacy.deleted-receipt")
    assert Client().get(reverse("privacy:deleted") + f"?r={good}").status_code == 200
    assert Client().get(reverse("privacy:deleted") + f"?r={good}x").status_code == 302  # tampered


def test_verification_failure_keeps_account_and_says_so(monkeypatch, media):
    user = seed_user()
    monkeypatch.setattr(Path, "unlink", lambda self, missing_ok=False: None)  # files "stick"
    client = signed_in(user)
    resp = client.post(reverse("privacy:delete_all"), {"confirm": "DELETE"})
    assert resp.status_code == 500
    assert "Your account was kept" in resp.content.decode()
    assert "has been deleted" not in resp.content.decode()
    assert User.objects.filter(pk=user.pk).exists() and rows_for(user) >= 8  # nothing half-done
    assert client.get(reverse("privacy:account")).status_code == 200  # still signed in


def test_rows_left_behind_abort_and_roll_back(monkeypatch):
    user = seed_user()
    before = rows_for(user)
    from django.db.models.query import QuerySet

    monkeypatch.setattr(QuerySet, "delete", lambda self: (0, {}))  # delete silently does nothing
    with pytest.raises(deletion.DeletionError):
        deletion.delete_data(user)
    monkeypatch.undo()
    assert rows_for(user) == before and User.objects.filter(pk=user.pk).exists()


def test_audit_records_event_names_and_ids_only_and_survives():
    user = seed_user()
    pk = user.pk
    deletion.delete_account(user)
    events = AuditEvent.objects.filter(user_id=pk)
    actions = set(events.values_list("action", flat=True))
    assert {AuditEvent.DELETE_ALL, AuditEvent.ACCOUNT_DELETE} <= actions
    blob = " ".join(str(vars(e)) for e in events)
    assert "seed@example.com" not in blob and "Seed User" not in blob and "85000" not in blob


def test_login_throttle_records_for_the_email_are_purged():
    user = seed_user()
    common = {
        "failures_since_start": 1,
        "user_agent": "",
        "get_data": "",
        "post_data": "",
        "http_accept": "",
        "path_info": "/",
        "attempt_time": user.date_joined,
    }
    AccessAttempt.objects.create(username=user.email, ip_address="203.0.113.5", **common)
    keep = AccessAttempt.objects.create(
        username="someone-else@example.com", ip_address="203.0.113.6", **common
    )
    deletion.delete_account(user)
    assert list(AccessAttempt.objects.values_list("pk", flat=True)) == [keep.pk]


def test_new_model_can_register_for_deletion(monkeypatch):
    """The documented extension point: another app's ready() calls register()."""
    monkeypatch.setattr(deletion, "_TARGETS", list(deletion._TARGETS))
    user = seed_user()
    EmailVerificationToken.issue(user)
    deletion.register("accounts.EmailVerificationToken")
    assert deletion.targets()[-1].label == "accounts.EmailVerificationToken"
    deletion.register("accounts.EmailVerificationToken")  # idempotent
    assert [t.label for t in deletion.targets()].count("accounts.EmailVerificationToken") == 1
    assert rows_for(user) >= 9
    deletion.delete_data(user)
    assert rows_for(user) == 0
    with pytest.raises(ValueError):
        deletion.register("accounts.User", file_dir="x")  # dir without key field


def test_every_user_owned_model_is_registered():
    """Fails when a new app adds a model with a user foreign key but forgets delete-all."""
    registered = {t.label for t in deletion.targets()}
    missing = []
    for model in apps.get_models():
        label = model._meta.label
        if label in registered or label in deletion.EXEMPT or model._meta.app_label == "auth":
            continue
        for field in model._meta.get_fields():
            related = getattr(field, "related_model", None)
            if field.name == "user" and related is User and not field.auto_created:
                missing.append(label)
    # axes and sessions are keyed by name/session key, not a user foreign key
    assert missing == [], f"register these in apps.privacy.deletion: {missing}"


def test_file_directory_constants_match_the_other_apps():
    from apps.documents.services import SLIPS_DIR
    from apps.imports.services import IMPORTS_DIR

    dirs = {t.label: t.file_dir for t in deletion.targets() if t.file_dir}
    assert dirs == {"imports.ImportBatch": IMPORTS_DIR, "documents.Document": SLIPS_DIR}


def test_end_to_end_consent_then_account_page_has_delete_zone():
    user = User.objects.create_user("zone@example.com", PW)
    record_consent(user)
    html = signed_in(user).get(reverse("privacy:account")).content.decode()
    assert "Delete all my data" in html and "<dialog" in html and "Keep my data" in html
