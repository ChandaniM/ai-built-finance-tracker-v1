"""Delete one salary slip (T-056, FR-22: kept until the user deletes it).

The file is removed first, then the row. If the file cannot be removed the row stays, so the
user can retry and nothing is left orphaned. The audit event carries the document id only.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.documents.models import Document
from apps.documents.services import remove_stored_file, slip_path

from . import audit
from .models import AuditEvent


def list_slips(user: Any):
    return Document.objects.for_user(user).filter(
        kind=Document.SALARY_SLIP, deleted_at__isnull=True
    )


def delete_slip(user: Any, doc: Document, request: Any = None) -> None:
    """Hard-delete the stored file and the row. `doc` must already be scoped to `user`."""
    if doc.user_id != user.pk:  # defence in depth; views fetch with get_for_user_or_404
        raise PermissionError("not the owner")
    doc_id = doc.pk
    with transaction.atomic():
        remove_stored_file(doc)
        if slip_path(doc.storage_key).exists():
            raise OSError("slip file still present after removal")
        doc.delete()
        audit.record(
            AuditEvent.SLIP_DELETE,
            user=user,
            object_type="Document",
            object_id=doc_id,
            request=request,
        )
