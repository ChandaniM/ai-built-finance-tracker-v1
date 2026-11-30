"""Server-side 30-minute inactivity timeout (T-018, FR-20, AQ-10).

The last-activity time lives in the server-side session, not in the browser. Each normal
request refreshes it. A request that arrives after the limit is signed out and sent to the
"you were signed out" page. The status endpoint reads the clock without refreshing it, so the
warning dialog polling cannot keep a session alive.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse

SESSION_KEY = "last_activity"


def now() -> float:
    """Seconds since epoch. One function so tests can shift time (no real waiting)."""
    return time.time()


def seconds_left(request: HttpRequest) -> int | None:
    """Seconds until timeout, or None when there is no activity stamp."""
    last = request.session.get(SESSION_KEY)
    if last is None:
        return None
    # ceil, not int(): int() truncates toward zero, so 0.99 s left read as 0 and signed the user
    # out up to 1 s early (S1-6). Signed out only when idle time is >= the full limit.
    return math.ceil(settings.SESSION_IDLE_TIMEOUT_SECONDS - (now() - last))


class IdleTimeoutMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            left = seconds_left(request)
            if left is not None and left <= 0:
                logout(request)  # flushes the server-side session
                if request.path == reverse("accounts:session_status"):
                    return JsonResponse({"expired": True}, status=401)
                return redirect("accounts:expired")
            if request.path != reverse("accounts:session_status"):
                request.session[SESSION_KEY] = now()
        return self.get_response(request)
