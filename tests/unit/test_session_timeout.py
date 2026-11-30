"""T-018: 30-minute server-side inactivity timeout. Time is shifted, never waited for."""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.accounts import middleware
from apps.profiles.models import record_consent
from tests.unit.conftest_onboarding import complete_onboarding

User = get_user_model()
pytestmark = pytest.mark.django_db
MIN = 60


@pytest.fixture
def clock(monkeypatch):
    """A fake clock the test moves forward."""
    t = {"now": 1_800_000_000.0}
    monkeypatch.setattr(middleware, "now", lambda: t["now"])
    return t


@pytest.fixture
def client(clock):
    u = User.objects.create_user("asha@example.com", "correct horse battery staple")
    record_consent(u)
    complete_onboarding(u)  # "/" redirects to onboarding until a profile exists (T-027)
    c = Client()
    c.force_login(u)
    assert c.get("/").status_code == 200  # first request stamps last_activity
    return c


def is_logged_in(c):
    return "_auth_user_id" in c.session


def test_active_user_stays_signed_in_past_30_min_total(client, clock):
    for _ in range(4):  # 4 x 20 min = 80 minutes, never idle for more than 20
        clock["now"] += 20 * MIN
        assert client.get("/").status_code == 200
    assert is_logged_in(client)


def test_idle_29_minutes_still_signed_in(client, clock):
    clock["now"] += 29 * MIN
    assert client.get("/").status_code == 200


def test_idle_31_minutes_signed_out_and_sent_to_expired_page(client, clock):
    clock["now"] += 31 * MIN
    r = client.get("/")
    assert r.status_code == 302 and r.url == reverse("accounts:expired")
    assert not is_logged_in(client)
    assert "signed out" in client.get(r.url).content.decode().lower()


def test_after_expiry_data_page_needs_login_again(client, clock):
    clock["now"] += 31 * MIN
    client.get("/")
    r = client.get("/")
    assert r.status_code == 302 and r.url.startswith(reverse("accounts:login"))


def test_expiry_is_server_side_old_session_cookie_is_dead(client, clock):
    cookie = client.cookies["sessionid"].value
    clock["now"] += 31 * MIN
    client.get("/")  # server ends the session
    replay = Client()
    replay.cookies["sessionid"] = cookie
    r = replay.get("/")
    assert r.status_code == 302 and r.url.startswith(reverse("accounts:login"))


def test_status_reports_time_left_and_does_not_refresh_clock(client, clock):
    clock["now"] += 10 * MIN
    assert client.get(reverse("accounts:session_status")).json() == {"seconds_left": 20 * MIN}
    clock["now"] += 10 * MIN
    # polling twice did not move the deadline: still counting from the last real request
    assert client.get(reverse("accounts:session_status")).json() == {"seconds_left": 10 * MIN}


def test_status_after_expiry_is_401_and_ends_session(client, clock):
    clock["now"] += 31 * MIN
    r = client.get(reverse("accounts:session_status"))
    assert r.status_code == 401 and r.json() == {"expired": True}
    assert not is_logged_in(client)


def test_polling_cannot_keep_session_alive(client, clock):
    for _ in range(7):
        clock["now"] += 5 * MIN
        client.get(reverse("accounts:session_status"))
    assert client.get("/").status_code == 302  # 35 minutes without a real request


def test_keepalive_resets_the_clock(client, clock):
    clock["now"] += 26 * MIN
    r = client.post(reverse("accounts:session_keepalive"))
    assert r.json() == {"seconds_left": 30 * MIN}
    clock["now"] += 20 * MIN
    assert client.get("/").status_code == 200


def test_keepalive_after_expiry_refused(client, clock):
    clock["now"] += 31 * MIN
    assert client.post(reverse("accounts:session_keepalive")).status_code in (401, 302)
    assert not is_logged_in(client)


def test_status_for_anonymous_is_401():
    assert Client().get(reverse("accounts:session_status")).status_code == 401


def test_warning_dialog_in_page_with_server_config(client):
    html = client.get("/").content.decode()
    assert 'id="session-dialog"' in html and 'data-warn-seconds="300"' in html
    assert reverse("accounts:session_status") in html and "js/session.js" in html
    assert "Stay signed in" in html


def test_no_warning_dialog_for_anonymous():
    assert "session-dialog" not in Client().get(reverse("accounts:login")).content.decode()


def test_boundary_1799_seconds_idle_still_signed_in(client, clock):
    clock["now"] += 1799
    assert client.get("/").status_code == 200


def test_boundary_1799_point_01_seconds_idle_still_signed_in(client, clock):
    clock["now"] += 1799.01  # S1-6: int() truncation used to sign this out
    assert client.get("/").status_code == 200


def test_boundary_1800_seconds_idle_signed_out(client, clock):
    clock["now"] += 1800
    r = client.get("/")
    assert r.status_code == 302 and r.url == reverse("accounts:expired")
