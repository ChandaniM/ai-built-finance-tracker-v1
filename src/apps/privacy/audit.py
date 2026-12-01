"""Write to the audit log. The only entry point: `record(...)`. No amounts, no file names."""

from __future__ import annotations

import hashlib
import hmac
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.utils import timezone

from .models import AuditEvent

AUDIT_RETENTION_DAYS = 365  # arch s.6: kept 12 months


def hash_ip(ip: str | None) -> str:
    """Keyed SHA-256 of the address so events can be correlated but the IP is not recoverable."""
    if not ip:
        return ""
    key = ("audit-ip:" + settings.SECRET_KEY).encode()
    return hmac.new(key, ip.encode(), hashlib.sha256).hexdigest()


def client_ip(request: Any) -> str | None:
    return request.META.get("REMOTE_ADDR") if request is not None else None


def record(
    action: str,
    *,
    user: Any = None,
    user_id: int | None = None,
    actor: Any = None,
    obj: Any = None,
    object_type: str = "",
    object_id: Any = "",
    request: Any = None,
) -> AuditEvent:
    """Create one event. `obj` (a model instance) supplies object_type and object_id."""
    if obj is not None:
        object_type = type(obj).__name__
        object_id = obj.pk
    if user is not None:
        user_id = user.pk
    return AuditEvent.objects.create(
        user_id=user_id,
        actor_id=getattr(actor, "pk", None),
        action=action,
        object_type=object_type,
        object_id=str(object_id) if object_id != "" else "",
        ip_hash=hash_ip(client_ip(request)),
    )


def purge_expired(now=None) -> int:
    """Delete events older than the retention window. Returns how many were removed."""
    cutoff = (now or timezone.now()) - timedelta(days=AUDIT_RETENTION_DAYS)
    deleted, _ = AuditEvent.objects.filter(at__lt=cutoff).delete()
    return deleted
