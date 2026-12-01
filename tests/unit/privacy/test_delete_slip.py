"""T-056: a user deletes one salary slip: file and row gone, audit by id, owner only."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.documents.models import Document
from apps.documents.services import slip_path, store_slip
from apps.privacy.models import AuditEvent
from tests.unit.conftest_onboarding import pdf_bytes
from tests.unit.privacy.helpers import PW, User, media_files, seed_user

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def signed_in(user):
    client = Client()
    client.force_login(user)
    return client


def test_account_page_shows_slip_with_delete_button():
    user = seed_user()
    doc = Document.objects.for_user(user).get()
    page = signed_in(user).get(reverse("privacy:account"))
    html = page.content.decode()
    assert page.status_code == 200
    assert "Delete slip" in html and str(doc.pk) in html
    assert reverse("privacy:delete_slip", args=[doc.pk]) in html


def test_delete_removes_file_and_row_and_audits_id_only(media):
    user = seed_user(with_staged_file=False)
    doc = Document.objects.for_user(user).get()
    path = slip_path(doc.storage_key)
    assert path.is_file()
    resp = signed_in(user).post(reverse("privacy:delete_slip", args=[doc.pk]))
    assert resp.status_code == 302
    assert not path.exists() and media_files(media) == []
    assert not Document.objects.for_user(user).exists()
    ev = AuditEvent.objects.get(action=AuditEvent.SLIP_DELETE)
    assert ev.object_type == "Document" and ev.object_id == str(doc.pk) and ev.user_id == user.pk
    assert doc.storage_key not in str(vars(ev))


def test_page_says_no_slip_after_delete():
    user = seed_user()
    client = signed_in(user)
    doc = Document.objects.for_user(user).get()
    page = client.post(reverse("privacy:delete_slip", args=[doc.pk]), follow=True)
    assert "No slip stored" in page.content.decode()
    assert "Your salary slip has been deleted." in page.content.decode()


def test_get_is_refused_nothing_deleted():
    user = seed_user()
    doc = Document.objects.for_user(user).get()
    assert signed_in(user).get(reverse("privacy:delete_slip", args=[doc.pk])).status_code == 405
    assert slip_path(doc.storage_key).is_file()


def test_other_users_slip_is_404_and_untouched():
    owner = seed_user("owner@example.com")
    intruder = User.objects.create_user("x@example.com", PW)
    from apps.profiles.models import record_consent

    record_consent(intruder)
    doc = Document.objects.for_user(owner).get()
    resp = signed_in(intruder).post(reverse("privacy:delete_slip", args=[doc.pk]))
    assert resp.status_code == 404
    assert slip_path(doc.storage_key).is_file() and Document.objects.for_user(owner).exists()


def test_anonymous_is_sent_to_sign_in():
    user = seed_user()
    doc = Document.objects.for_user(user).get()
    resp = Client().post(reverse("privacy:delete_slip", args=[doc.pk]))
    assert resp.status_code == 302 and "/accounts/login/" in resp["Location"]
    assert Document.objects.for_user(user).exists()


def test_second_slip_is_kept_when_one_is_deleted(media):
    user = seed_user(with_staged_file=False)
    second = store_slip(user, SimpleUploadedFile("t.pdf", pdf_bytes(4096)), "application/pdf")
    first = Document.objects.for_user(user).exclude(pk=second.pk).get()
    signed_in(user).post(reverse("privacy:delete_slip", args=[first.pk]))
    assert slip_path(second.storage_key).is_file()
    assert Document.objects.for_user(user).count() == 1


def test_account_nav_item_still_present():
    user = seed_user()
    html = signed_in(user).get(reverse("privacy:account")).content.decode()
    assert 'aria-current="page"' in html and "Account" in html
