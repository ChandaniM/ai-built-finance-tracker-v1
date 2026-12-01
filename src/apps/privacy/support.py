"""Support/admin access to a user's data (T-059, FR-26, AQ-7).

OFF by default: the Django admin site is not installed or routed, and this view answers 404 unless
settings.PRIVACY_SUPPORT_VIEW_ENABLED is True (not set anywhere by default). Even when enabled it
needs a staff account, shows ONLY row counts per data type (no amounts, names or file names), and
writes an `admin_view` audit event BEFORE anything is shown.
"""

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from . import audit
from .deletion import targets
from .models import AuditEvent


def support_user_view(request: HttpRequest, user_id: int) -> HttpResponse:
    if not getattr(settings, "PRIVACY_SUPPORT_VIEW_ENABLED", False):
        raise Http404
    actor = request.user
    if not (actor.is_authenticated and actor.is_active and actor.is_staff):
        raise Http404  # do not reveal the page exists
    from django.contrib.auth import get_user_model

    subject = get_user_model().objects.filter(pk=user_id).first()
    audit.record(
        AuditEvent.ADMIN_VIEW,
        user_id=user_id,
        actor=actor,
        object_type="User",
        object_id=user_id,
        request=request,
    )
    if subject is None:
        raise Http404
    counts = [(t.label, t.rows(subject).count()) for t in targets()]
    response = render(request, "privacy/support_user.html", {"subject": subject, "counts": counts})
    response["Cache-Control"] = "private, no-store"
    return response
