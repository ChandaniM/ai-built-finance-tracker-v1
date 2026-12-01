"""T-055: audit log records event names and ids only; consent and login are captured."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.privacy import audit
from apps.privacy.models import AuditEvent
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"


def test_model_has_no_field_that_could_hold_amounts_or_names():
    names = {f.name for f in AuditEvent._meta.get_fields()}
    assert names == {
        "id",
        "user_id",
        "actor_id",
        "action",
        "object_type",
        "object_id",
        "at",
        "ip_hash",
    }


def test_consent_is_recorded_with_ids_only():
    user = User.objects.create_user("a@example.com", PW)
    consent = record_consent(user)
    ev = AuditEvent.objects.get(action=AuditEvent.CONSENT_GIVEN)
    assert ev.user_id == user.pk
    assert ev.object_type == "Consent" and ev.object_id == str(consent.pk)


def test_login_is_recorded_and_ip_is_hashed():
    User.objects.create_user("b@example.com", PW)
    client = Client(REMOTE_ADDR="203.0.113.9")
    resp = client.post(reverse("accounts:login"), {"username": "b@example.com", "password": PW})
    assert resp.status_code == 302
    ev = AuditEvent.objects.get(action=AuditEvent.LOGIN)
    assert "203.0.113.9" not in ev.ip_hash and len(ev.ip_hash) == 64
    assert ev.ip_hash == audit.hash_ip("203.0.113.9")
    assert audit.hash_ip("203.0.113.10") != ev.ip_hash
    assert audit.hash_ip(None) == ""


def test_record_stringifies_object_id_and_stores_no_extra_text():
    user = User.objects.create_user("c@example.com", PW)
    ev = audit.record(AuditEvent.EXPORT, user=user, object_type="Export", object_id=7)
    assert ev.object_id == "7"
    dumped = " ".join(str(v) for v in vars(ev).values())
    assert "c@example.com" not in dumped


def test_events_older_than_twelve_months_are_purged():
    old = audit.record(AuditEvent.LOGIN, user_id=1)
    AuditEvent.objects.filter(pk=old.pk).update(at=timezone.now() - timedelta(days=400))
    audit.record(AuditEvent.LOGIN, user_id=1)
    assert audit.purge_expired() == 1
    assert AuditEvent.objects.count() == 1


def test_audit_survives_user_deletion():
    user = User.objects.create_user("d@example.com", PW)
    record_consent(user)
    pk = user.pk
    user.delete()
    assert AuditEvent.objects.filter(user_id=pk, action=AuditEvent.CONSENT_GIVEN).exists()
