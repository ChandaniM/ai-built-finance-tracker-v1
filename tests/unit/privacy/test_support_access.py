"""T-059: admin area off by default; any admin view of user data is logged."""

import pytest
from django.conf import settings
from django.test import Client
from django.urls import reverse

from apps.privacy.models import AuditEvent
from tests.unit.privacy.helpers import PW, User, seed_user

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def staff_client():
    staff = User.objects.create_user("staff@example.com", PW, is_staff=True)
    client = Client()
    client.force_login(staff)
    return staff, client


def test_django_admin_is_not_installed_or_routed():
    assert "django.contrib.admin" not in settings.INSTALLED_APPS
    assert Client().get("/admin/").status_code == 404
    assert not getattr(settings, "PRIVACY_SUPPORT_VIEW_ENABLED", False)


def test_off_by_default_even_for_staff_and_nothing_logged():
    subject = seed_user()
    _, client = staff_client()
    assert client.get(reverse("privacy:support_user", args=[subject.pk])).status_code == 404
    assert not AuditEvent.objects.filter(action=AuditEvent.ADMIN_VIEW).exists()


def test_enabled_requires_staff(settings):
    settings.PRIVACY_SUPPORT_VIEW_ENABLED = True
    subject = seed_user()
    normal = Client()
    normal.force_login(subject)
    url = reverse("privacy:support_user", args=[subject.pk])
    assert normal.get(url).status_code == 404
    assert Client().get(url).status_code == 404
    assert not AuditEvent.objects.filter(action=AuditEvent.ADMIN_VIEW).exists()


def test_enabled_staff_view_is_logged_with_actor_and_subject_ids(settings):
    settings.PRIVACY_SUPPORT_VIEW_ENABLED = True
    subject = seed_user()
    staff, client = staff_client()
    resp = client.get(reverse("privacy:support_user", args=[subject.pk]))
    html = resp.content.decode()
    assert resp.status_code == 200 and "ledger.Transaction" in html
    for private in ("seed@example.com", "Seed User", "85000"):
        assert private not in html
    ev = AuditEvent.objects.get(action=AuditEvent.ADMIN_VIEW)
    assert (ev.user_id, ev.actor_id, ev.object_id) == (subject.pk, staff.pk, str(subject.pk))


def test_lookup_of_missing_user_is_still_logged_then_404(settings):
    settings.PRIVACY_SUPPORT_VIEW_ENABLED = True
    _, client = staff_client()
    assert client.get(reverse("privacy:support_user", args=[999999])).status_code == 404
    assert AuditEvent.objects.filter(action=AuditEvent.ADMIN_VIEW, user_id=999999).exists()
