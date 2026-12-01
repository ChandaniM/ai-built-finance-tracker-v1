"""Arch s.9 integration: delete-all of a seeded user over HTTP against real Postgres leaves zero
rows and zero files. Prints before/after counts (run with -s to see them)."""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.privacy import deletion
from tests.unit.privacy.helpers import media_files, seed_user

pytestmark = pytest.mark.django_db


def test_delete_all_over_http_leaves_zero_rows_and_zero_files(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    user = seed_user()
    pk = user.pk
    per_model = {t.label: t.rows(user).count() for t in deletion.targets()}
    files_before = len(media_files(settings.MEDIA_ROOT))
    print("\nBEFORE rows:", per_model, "files:", files_before)
    assert sum(per_model.values()) > 0 and files_before == 2

    client = Client()
    client.force_login(user)
    resp = client.post(reverse("privacy:delete_all"), {"confirm": "DELETE"})
    assert resp.status_code == 302

    rows_after = {
        t.label: t.model._base_manager.filter(**{f"{t.user_field}_id": pk}).count()
        for t in deletion.targets()
    }
    files_after = len(media_files(settings.MEDIA_ROOT))
    users_after = get_user_model().objects.filter(pk=pk).count()
    print("AFTER rows:", rows_after, "total:", sum(rows_after.values()))
    print("AFTER files:", files_after, "user rows:", users_after)
    assert sum(rows_after.values()) == 0 and files_after == 0 and users_after == 0
