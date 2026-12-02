"""Rate limits that axes does not cover: sign-up (T-108) and per-IP login failures (T-109).

Database backed so the numbers hold across gunicorn workers. The client IP comes from axes'
resolver, which reads REMOTE_ADDR unless AXES_IPWARE_PROXY_COUNT is set (trusted proxy
setting, see settings). X-Forwarded-For is never trusted on its own.
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import timedelta

from axes.helpers import get_client_ip_address
from axes.models import AccessAttempt
from django.conf import settings
from django.db.models import Sum
from django.http import HttpRequest
from django.utils import timezone

from .models import SignupAttempt


def trusted_client_ip(request: HttpRequest) -> str:
    """The AXES_CLIENT_IP_CALLABLE. REMOTE_ADDR, unless TRUSTED_PROXY_COUNT (number of proxies
    we run in front of the app) is above 0: then the address that many entries from the right of
    X-Forwarded-For, which is the one our own outermost proxy appended. Anything a client put
    further left is ignored."""
    remote = request.META.get("REMOTE_ADDR", "")
    count = settings.TRUSTED_PROXY_COUNT
    if count <= 0:
        return remote
    parts = [
        p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()
    ]
    return parts[-count] if len(parts) >= count else remote


def client_ip(request: HttpRequest) -> str:
    return get_client_ip_address(request) or ""


def _keyed(kind: str, value: str) -> str:
    key = (f"signup-{kind}:" + settings.SECRET_KEY).encode()
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def signup_limited_and_record(request: HttpRequest, email: str) -> bool:
    """Record this attempt. True when the IP or the email is over its hourly limit."""
    now = timezone.now()
    SignupAttempt.objects.filter(created_at__lt=now - timedelta(days=1)).delete()
    ip_hash, email_hash = _keyed("ip", client_ip(request)), _keyed("email", email.lower())
    since = now - timedelta(hours=1)
    recent = SignupAttempt.objects.filter(created_at__gt=since)
    over = (
        recent.filter(ip_hash=ip_hash).count() >= settings.SIGNUP_IP_LIMIT_PER_HOUR
        or recent.filter(email_hash=email_hash).count() >= settings.SIGNUP_EMAIL_LIMIT_PER_HOUR
    )
    if not over:  # refused attempts are not counted, so the window frees up on its own
        SignupAttempt.objects.create(ip_hash=ip_hash, email_hash=email_hash)
    return over


def login_ip_limited(request: HttpRequest) -> bool:
    """True when failed logins from this IP, summed over ALL emails inside the axes cool-off
    window, reached the per-IP limit (password spraying, S1-2)."""
    since = timezone.now() - settings.AXES_COOLOFF_TIME
    total = AccessAttempt.objects.filter(
        ip_address=client_ip(request), attempt_time__gt=since
    ).aggregate(n=Sum("failures_since_start"))["n"]
    return (total or 0) >= settings.LOGIN_IP_FAILURE_LIMIT
