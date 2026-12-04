"""T-017 / S1-5: single-use tokens must never reach the log (arch s.6)."""

import logging
import re

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client

from apps.core.logfilters import RedactTokensFilter, redact

User = get_user_model()
pytestmark = pytest.mark.django_db
SECRET = "SECRETtoken_abc-123"  # pragma: allowlist secret


@pytest.fixture
def captured():
    """Real handler on the root logger with the same filter settings.LOGGING puts on its handler."""
    import io

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(RedactTokensFilter())
    root = logging.getLogger()
    root.addHandler(handler)
    yield stream
    root.removeHandler(handler)


def test_settings_attach_the_filter_to_the_console_handler():
    from django.conf import settings

    assert settings.LOGGING["handlers"]["console"]["filters"] == [
        "redact_tokens",
        "redact_sensitive",  # T-115 hook point, filled by T-031
    ]
    assert settings.LOGGING["root"]["handlers"] == ["console"]


@pytest.mark.parametrize("kind", ["reset", "verify"])
def test_410_on_bad_token_logs_no_token(captured, kind):
    r = Client().get(f"/accounts/{kind}/{SECRET}/")
    assert r.status_code == 410
    out = captured.getvalue()
    assert f"Gone: /accounts/{kind}/***/" in out  # the line is still logged, redacted
    assert SECRET not in out


def test_400_on_weak_password_logs_no_live_token(captured):
    u = User.objects.create_user("asha@example.com", "correct horse battery staple")
    c = Client()
    c.post("/accounts/reset/", {"email": u.email})
    token = re.search(r"/accounts/reset/([\w-]+)/", mail.outbox[-1].body).group(1)
    r = c.get(f"/accounts/reset/{token}/")
    page = c.get(r.url)
    assert page.status_code == 200
    # pragma: allowlist nextline secret
    c.post(r.url, {"password": "short"})  # 400 logged with the request path
    out = captured.getvalue()
    assert "Bad Request: /accounts/reset/set-password/" in out
    assert token not in out


def test_redact_keeps_fixed_segments_and_other_paths():
    assert redact("Gone: /accounts/verify/resend/") == "Gone: /accounts/verify/resend/"
    assert redact("x /accounts/reset/set-password/ y") == "x /accounts/reset/set-password/ y"
    assert redact("GET /accounts/reset/abc_D-9/ 410") == "GET /accounts/reset/***/ 410"
    assert redact("GET /accounts/verify/abc?x=1 200") == "GET /accounts/verify/***?x=1 200"
    assert redact("/accounts/login/") == "/accounts/login/"
