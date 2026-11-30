"""T-014 sign-up, T-015 email verification, T-016 login/logout/throttling."""

import re
from datetime import timedelta

import pytest
from axes.models import AccessAttempt
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import EmailVerificationToken

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"


@pytest.fixture
def client():
    return Client(enforce_csrf_checks=True)


def csrf_post(client, url, data):
    client.get(url)
    data = {**data, "csrfmiddlewaretoken": client.cookies["csrftoken"].value}
    return client.post(url, data)


def link_from_outbox():
    return re.search(r"https?://\S+/accounts/verify/[\w-]+/", mail.outbox[-1].body).group(0)


# ---------------- T-014 ----------------
def test_signup_page_renders_labelled_fields():
    r = Client().get(reverse("accounts:signup"))
    html = r.content.decode()
    assert r.status_code == 200
    assert '<label for="email">Email</label>' in html
    assert '<label for="password">Password</label>' in html
    assert "csrfmiddlewaretoken" in html
    assert 'autocomplete="new-password"' in html


def test_signup_creates_account_logs_in_and_emails(client):
    r = csrf_post(client, reverse("accounts:signup"), {"email": "Asha@Example.com", "password": PW})
    assert r.status_code == 302
    u = User.objects.get(email="asha@example.com")
    assert u.password.startswith("argon2$")
    assert not u.is_email_verified
    assert client.get("/").context["user"].is_authenticated
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["asha@example.com"]


def test_signup_csrf_enforced(client):
    r = client.post(reverse("accounts:signup"), {"email": "a@example.com", "password": PW})
    assert r.status_code == 403
    assert not User.objects.exists()


def _err(client, email, pw):
    r = csrf_post(client, reverse("accounts:signup"), {"email": email, "password": pw})
    assert r.status_code == 400
    assert not User.objects.exists()
    return r.content.decode()


def test_signup_invalid_email_error_tied_to_field(client):
    html = _err(client, "asha@", PW)
    assert "Enter a valid email, like asha@example.com." in html
    assert 'id="email-e"' in html and 'aria-describedby="email-e"' in html
    assert 'aria-invalid="true"' in html


def test_signup_short_password_shows_count(client):
    html = _err(client, "asha@example.com", "short")
    assert "Password needs at least 12 characters. You have 5." in html
    assert 'aria-describedby="password-h password-e"' in html


def test_signup_common_password_rejected(client):
    html = _err(client, "asha@example.com", "password1234")
    assert "too common" in html


def test_signup_password_similar_to_email_rejected(client):
    html = _err(client, "ashaverma@example.com", "ashaverma1234")
    assert 'id="password-e"' in html


def test_signup_duplicate_email_rejected_case_insensitive(client):
    User.objects.create_user("asha@example.com", PW)
    r = csrf_post(client, reverse("accounts:signup"), {"email": "ASHA@example.com", "password": PW})
    assert r.status_code == 400
    assert User.objects.count() == 1


def test_signup_script_in_email_is_escaped(client):
    html = _err(client, "<script>x</script>", PW)
    assert "<script>x</script>" not in html


# ---------------- T-015 ----------------
def _signup(client, email="asha@example.com"):
    csrf_post(client, reverse("accounts:signup"), {"email": email, "password": PW})
    return User.objects.get(email=email)


def test_verification_link_verifies_once(client):
    u = _signup(client)
    link = link_from_outbox()
    assert Client().get(link).status_code == 200
    u.refresh_from_db()
    assert u.is_email_verified
    second = Client().get(link)
    assert second.status_code == 410
    assert "no longer works" in second.content.decode()


def test_token_stored_hashed_only(client):
    _signup(client)
    raw = link_from_outbox().rstrip("/").rsplit("/", 1)[1]
    assert not EmailVerificationToken.objects.filter(token_hash=raw).exists()
    assert EmailVerificationToken.objects.count() == 1


def test_expired_token_rejected(client):
    u = _signup(client)
    EmailVerificationToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert Client().get(link_from_outbox()).status_code == 410
    u.refresh_from_db()
    assert not u.is_email_verified


def test_garbage_token_rejected():
    assert Client().get(reverse("accounts:verify", args=["nope"])).status_code == 410


def test_resend_invalidates_old_link(client):
    u = _signup(client)
    old = link_from_outbox()
    EmailVerificationToken.objects.update(created_at=timezone.now() - timedelta(minutes=5))
    client.post(
        reverse("accounts:resend"), {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
    )
    assert len(mail.outbox) == 2
    assert Client().get(old).status_code == 410
    assert Client().get(link_from_outbox()).status_code == 200
    u.refresh_from_db()
    assert u.is_email_verified


def test_resend_is_rate_limited(client):
    _signup(client)
    client.post(
        reverse("accounts:resend"), {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
    )
    assert len(mail.outbox) == 1  # only the sign-up mail; a second within 60 s is refused


def test_resend_requires_login():
    r = Client().post(reverse("accounts:resend"))
    assert r.status_code in (302, 403)
    assert len(mail.outbox) == 0


def test_banner_shown_until_verified(client):
    _signup(client)
    assert "Confirm your email" in client.get("/").content.decode()
    Client().get(link_from_outbox())
    assert "Confirm your email" not in client.get("/").content.decode()


# ---------------- T-016 ----------------
@pytest.fixture
def user():
    return User.objects.create_user("asha@example.com", PW)


def login(client, email, pw):
    return csrf_post(client, reverse("accounts:login"), {"username": email, "password": pw})


def test_login_page_renders():
    html = Client().get(reverse("accounts:login")).content.decode()
    assert '<label for="email">Email</label>' in html and 'name="username"' in html
    assert 'autocomplete="current-password"' in html


def test_login_success_and_logout(client, user):
    assert login(client, "ASHA@example.com", PW).status_code == 302
    assert client.get("/").context["user"].is_authenticated
    client.post(
        reverse("accounts:logout"), {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
    )
    assert not client.get("/").context["user"].is_authenticated


def test_logout_get_not_allowed(client, user):
    login(client, "asha@example.com", PW)
    assert client.get(reverse("accounts:logout")).status_code == 405


def test_wrong_password_and_unknown_email_give_identical_generic_error(client, user):
    a = login(client, "asha@example.com", "wrong-password-123")
    b = login(Client(enforce_csrf_checks=True), "nobody@example.com", "wrong-password-123")
    assert a.status_code == b.status_code == 400
    for r in (a, b):
        assert "Email or password is incorrect. Check them and try again." in r.content.decode()

    def strip(r):
        return re.sub(r'csrfmiddlewaretoken" value="[^"]+"|value="[^"]*"', "", r.content.decode())

    assert strip(a) == strip(b)


def test_inactive_user_gets_same_generic_error(client, user):
    user.is_active = False
    user.save()
    r = login(client, "asha@example.com", PW)
    assert "Email or password is incorrect" in r.content.decode()


def test_login_csrf_enforced(client, user):
    r = client.post(reverse("accounts:login"), {"username": "asha@example.com", "password": PW})
    assert r.status_code == 403


def test_throttle_locks_after_5_failures_even_with_right_password(client, user):
    for _ in range(5):
        assert login(client, "asha@example.com", "wrong-password-123").status_code in (400, 429)
    r = login(client, "asha@example.com", PW)
    assert r.status_code == 429
    assert "Too many sign-in attempts" in r.content.decode()
    assert not client.get("/").context["user"].is_authenticated


def test_throttle_applies_to_unknown_emails_too(client):
    for _ in range(5):
        login(client, "ghost@example.com", "wrong-password-123")
    assert login(client, "ghost@example.com", "wrong-password-123").status_code == 429


def test_throttle_does_not_lock_other_accounts(client, user):
    for _ in range(5):
        login(client, "ghost@example.com", "wrong-password-123")
    assert login(client, "asha@example.com", PW).status_code == 302


def test_success_resets_failures(client, user):
    for _ in range(3):
        login(client, "asha@example.com", "wrong-password-123")
    assert login(client, "asha@example.com", PW).status_code == 302
    assert AccessAttempt.objects.count() == 0


def test_session_cookie_flags(client, user):
    r = login(client, "asha@example.com", PW)
    c = r.cookies["sessionid"]
    assert c["httponly"] and c["samesite"] == "Lax"


def test_throttle_cannot_be_dodged_by_email_case(client, user):
    for email in ["asha@example.com", "ASHA@example.com", "Asha@Example.com"] * 2:
        login(client, email, "wrong-password-123")
    assert login(client, "asha@EXAMPLE.com", PW).status_code == 429
