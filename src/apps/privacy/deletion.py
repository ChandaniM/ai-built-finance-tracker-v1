"""Delete all of a user's data, verify it is gone, then delete the account (FR-18, US-5).

Order (arch s.6): files first, then rows (one transaction), then verify zero rows and zero files,
then the account and its sessions. Verification failing raises `DeletionError` and the account is
KEPT, so the user can retry; nothing is reported as deleted that was not.

HOW A NEW MODEL JOINS DELETE-ALL (e.g. Holding in Sprint 6): in that app's `AppConfig.ready()`:

    from apps.privacy.deletion import register
    register("holdings.Holding")                       # rows only
    register("imports.ImportBatch", file_dir="imports", file_key_field="storage_key")  # + files

`register` takes the model label, the field linking to the user (default "user"), and optionally
the sub-directory of MEDIA_ROOT and the field holding the stored file's key. Register a model
BEFORE any model it must outlive (children first): targets are deleted in registration order.
A model with a ForeignKey(User, on_delete=CASCADE) that is NOT registered is still removed when
the account is deleted, but it is then not counted in the verification, so register every model.
`tests/unit/privacy/test_delete_all.py::test_every_user_owned_model_is_registered` fails if a
model with a user foreign key is neither registered nor listed in EXEMPT.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.apps import apps
from django.conf import settings
from django.db import transaction

from . import audit
from .models import AuditEvent


class DeletionError(Exception):
    """Verification found something left, or a file could not be removed. Account is kept."""


@dataclass(frozen=True)
class Target:
    label: str  # "app_label.ModelName"
    user_field: str = "user"
    file_dir: str = ""  # sub-directory of MEDIA_ROOT, "" when the model has no file
    file_key_field: str = ""  # field holding the file's storage key

    @property
    def model(self):
        return apps.get_model(self.label)

    def rows(self, user):
        # _base_manager is a plain manager: works for ScopedManager models and ordinary ones.
        return self.model._base_manager.filter(**{f"{self.user_field}_id": user.pk})


@dataclass
class Report:
    rows_remaining: int
    files_remaining: int
    verified_at: float


_TARGETS: list[Target] = []

# Models with a user FK that are deliberately NOT in the registry (reason in the comment).
EXEMPT = {
    "accounts.EmailVerificationToken",  # removed by the account delete cascade; no user content
    "accounts.PasswordResetToken",  # same
}


def register(
    label: str, *, user_field: str = "user", file_dir: str = "", file_key_field: str = ""
) -> None:
    """Add a model to delete-all. Idempotent (safe if ready() runs twice)."""
    if bool(file_dir) != bool(file_key_field):
        raise ValueError("file_dir and file_key_field go together")
    target = Target(label, user_field, file_dir, file_key_field)
    if target not in _TARGETS:
        _TARGETS.append(target)


def targets() -> list[Target]:
    return list(_TARGETS)


def register_core() -> None:
    """Models that exist today. Children first: Transaction before Category (RESTRICT)."""
    register("ledger.Transaction")
    register("ledger.Category")
    register("imports.ImportBatch", file_dir="imports", file_key_field="storage_key")
    # Saved column mappings live on ImportBatch.column_mapping, so they go with the batches.
    register("documents.Document", file_dir="slips", file_key_field="storage_key")
    register("profiles.Profile")
    register("profiles.Consent")


def _file_paths(user) -> list[Path]:
    root = Path(settings.MEDIA_ROOT)
    paths: list[Path] = []
    for t in _TARGETS:
        if not t.file_dir:
            continue
        for key in (
            t.rows(user).exclude(**{t.file_key_field: ""}).values_list(t.file_key_field, flat=True)
        ):
            paths.append(root / t.file_dir / key)
    return paths


def _count_rows(user) -> int:
    return sum(t.rows(user).count() for t in _TARGETS)


def delete_data(user, request: Any = None) -> Report:
    """Remove files and rows for `user`, keep the account. Raises DeletionError if any stays."""
    paths = _file_paths(user)
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            raise DeletionError("a stored file could not be removed") from exc
    left_files = sum(1 for p in paths if p.exists())
    if left_files:
        raise DeletionError(f"{left_files} file(s) still present")
    with transaction.atomic():
        for t in _TARGETS:
            t.rows(user).delete()
        left_rows = _count_rows(user)
        if left_rows:
            raise DeletionError(f"{left_rows} row(s) still present")  # rolls back
        audit.record(AuditEvent.DELETE_ALL, user=user, request=request)
    return Report(rows_remaining=_count_rows(user), files_remaining=0, verified_at=time.time())


def end_sessions(user) -> int:
    """Delete every live session belonging to `user` (all devices). Returns how many."""
    from django.contrib.sessions.models import Session
    from django.utils import timezone

    ended = 0
    for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
        if str(session.get_decoded().get("_auth_user_id")) == str(user.pk):
            session.delete()
            ended += 1
    return ended


def _purge_login_throttle_records(email: str) -> None:
    """django-axes keeps the email and IP of login attempts; they are personal data too."""
    from axes.models import AccessAttempt, AccessLog

    AccessAttempt.objects.filter(username=email).delete()
    AccessLog.objects.filter(username=email).delete()


def delete_account(user, request: Any = None) -> Report:
    """Delete all data, then the account and every session. Login stops working.

    Raises DeletionError (account kept) if the data could not be verified as gone.
    """
    report = delete_data(user, request)
    user_pk, email = user.pk, user.email
    with transaction.atomic():
        end_sessions(user)
        _purge_login_throttle_records(email)
        audit.record(AuditEvent.ACCOUNT_DELETE, user_id=user_pk, request=request)
        user.delete()
    from django.contrib.auth import get_user_model

    if get_user_model().objects.filter(pk=user_pk).exists():
        raise DeletionError("account row still present")
    return report
