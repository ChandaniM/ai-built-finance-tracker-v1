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


def authed(client):
    return "_auth_user_id" in client.session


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


def test_signup_creates_unverified_account_emails_and_does_not_sign_in(client):
    r = csrf_post(client, reverse("accounts:signup"), {"email": "Asha@Example.com", "password": PW})
    assert r.status_code == 302 and r["Location"] == reverse("accounts:check_email")
    u = User.objects.get(email="asha@example.com")
    assert u.password.startswith("argon2$")
    assert not u.is_email_verified
    assert not authed(client)  # T-108: no sign-in at sign-up, so new and existing look alike
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["asha@example.com"]
    assert "Confirm your email" in mail.outbox[0].subject


def _strip(r):
    return re.sub(r'csrfmiddlewaretoken" value="[^"]+"|value="[^"]*"', "", r.content.decode())


def test_signup_new_and_registered_email_get_identical_response(client):
    """S1-1: the response must not reveal whether the email is registered."""
    User.objects.create_user("taken@example.com", PW)
    url = reverse("accounts:signup")
    new = csrf_post(client, url, {"email": "fresh@example.com", "password": PW})
    old = csrf_post(
        Client(enforce_csrf_checks=True), url, {"email": "taken@example.com", "password": PW}
    )
    assert (new.status_code, new["Location"]) == (old.status_code, old["Location"])
    page = client.get(new["Location"])
    assert "Check your email to continue" in page.content.decode()
    assert "already" not in page.content.decode().lower().replace("if you already have", "")
    assert _strip(page) == _strip(Client().get(old["Location"]))


def test_signup_registered_email_creates_nothing_and_sends_notice(client):
    existing = User.objects.create_user("taken@example.com", "another long password 1")
    csrf_post(client, reverse("accounts:signup"), {"email": "TAKEN@example.com", "password": PW})
    assert User.objects.count() == 1
    existing.refresh_from_db()
    assert existing.check_password("another long password 1")  # nothing was changed
    assert EmailVerificationToken.objects.count() == 0
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["taken@example.com"]
    assert "Someone tried to sign up" in mail.outbox[0].subject
    assert "/accounts/verify/" not in mail.outbox[0].body


def test_signup_limited_per_ip(client, settings):
    settings.SIGNUP_IP_LIMIT_PER_HOUR = 3
    url = reverse("accounts:signup")
    for i in range(3):
        assert (
            csrf_post(client, url, {"email": f"u{i}@example.com", "password": PW}).status_code
            == 302
        )
    r = csrf_post(client, url, {"email": "u9@example.com", "password": PW})
    assert r.status_code == 429 and "Too many sign-up attempts" in r.content.decode()
    assert not User.objects.filter(email="u9@example.com").exists()


def test_signup_limited_per_email_even_when_registered(client, settings):
    settings.SIGNUP_IP_LIMIT_PER_HOUR = 100
    settings.SIGNUP_EMAIL_LIMIT_PER_HOUR = 2
    User.objects.create_user("taken@example.com", PW)
    url = reverse("accounts:signup")
    for _ in range(2):
        assert (
            csrf_post(client, url, {"email": "taken@example.com", "password": PW}).status_code
            == 302
        )
    assert csrf_post(client, url, {"email": "taken@example.com", "password": PW}).status_code == 429
    assert len(mail.outbox) == 2  # the refused attempt sent nothing


def test_signup_limit_frees_after_an_hour(client, settings):
    from apps.accounts.models import SignupAttempt

    settings.SIGNUP_IP_LIMIT_PER_HOUR = 1
    url = reverse("accounts:signup")
    assert csrf_post(client, url, {"email": "a1@example.com", "password": PW}).status_code == 302
    assert csrf_post(client, url, {"email": "a2@example.com", "password": PW}).status_code == 429
    SignupAttempt.objects.update(created_at=timezone.now() - timedelta(hours=2))
    assert csrf_post(client, url, {"email": "a2@example.com", "password": PW}).status_code == 302


def test_signup_attempts_store_only_hashes(client):
    from apps.accounts.models import SignupAttempt

    csrf_post(client, reverse("accounts:signup"), {"email": "asha@example.com", "password": PW})
    row = SignupAttempt.objects.get()
    assert (
        "asha" not in row.email_hash
        and len(row.email_hash) == 64
        and "127.0.0.1" not in row.ip_hash
    )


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


def test_signup_duplicate_email_case_insensitive_creates_no_second_account(client):
    User.objects.create_user("asha@example.com", PW)
    r = csrf_post(client, reverse("accounts:signup"), {"email": "ASHA@example.com", "password": PW})
    assert r.status_code == 302  # neutral, not an error (T-108)
    assert User.objects.count() == 1


def test_signup_script_in_email_is_escaped(client):
    html = _err(client, "<script>x</script>", PW)
    assert "<script>x</script>" not in html


# ---------------- T-015 ----------------
def _signup(client, email="asha@example.com"):
    csrf_post(client, reverse("accounts:signup"), {"email": email, "password": PW})
    u = User.objects.get(email=email)
    # sign-up no longer signs in (T-108); sign in the way a user would
    r = csrf_post(client, reverse("accounts:login"), {"username": email, "password": PW})
    assert r.status_code == 302
    return u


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
    assert "Confirm your email" in client.get("/", follow=True).content.decode()
    Client().get(link_from_outbox())
    assert "Confirm your email" not in client.get("/", follow=True).content.decode()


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
    assert authed(client)
    client.post(
        reverse("accounts:logout"), {"csrfmiddlewaretoken": client.cookies["csrftoken"].value}
    )
    assert not authed(client)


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
    assert not authed(client)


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


# ---------------- T-109 per-IP limit across emails ----------------
def test_password_spraying_one_ip_many_emails_is_throttled(client, user, settings):
    settings.LOGIN_IP_FAILURE_LIMIT = 6
    for i in range(6):  # each email fails once: no (IP, email) pair ever reaches 5
        assert login(client, f"victim{i}@example.com", "Spring2026!!pw").status_code == 400
    r = login(client, "asha@example.com", PW)  # even a correct login from this IP is refused
    assert r.status_code == 429 and "Too many sign-in attempts" in r.content.decode()
    assert not authed(client)


def test_per_ip_limit_does_not_touch_other_ips(client, user, settings):
    settings.LOGIN_IP_FAILURE_LIMIT = 3
    for i in range(3):
        login(client, f"victim{i}@example.com", "Spring2026!!pw")
    other = Client(enforce_csrf_checks=True, REMOTE_ADDR="203.0.113.9")
    assert login(other, "asha@example.com", PW).status_code == 302


def test_per_ip_limit_expires_with_the_window(client, user, settings):
    settings.LOGIN_IP_FAILURE_LIMIT = 2
    for i in range(2):
        login(client, f"victim{i}@example.com", "Spring2026!!pw")
    AccessAttempt.objects.update(attempt_time=timezone.now() - timedelta(minutes=16))
    assert login(client, "asha@example.com", PW).status_code == 302


def test_forwarded_header_ignored_without_trusted_proxy(client, user, settings):
    settings.LOGIN_IP_FAILURE_LIMIT = 2
    for i in range(2):
        login(client, f"victim{i}@example.com", "Spring2026!!pw")
    spoof = Client(enforce_csrf_checks=True, HTTP_X_FORWARDED_FOR="198.51.100.77")
    assert login(spoof, "asha@example.com", PW).status_code == 429  # still the same REMOTE_ADDR


def test_trusted_proxy_count_reads_forwarded_for_from_the_right(settings):
    from django.test import RequestFactory

    from apps.accounts.throttle import trusted_client_ip

    settings.TRUSTED_PROXY_COUNT = 1
    req = RequestFactory().get(
        "/", HTTP_X_FORWARDED_FOR="6.6.6.6, 198.51.100.5", REMOTE_ADDR="10.0.0.2"
    )
    assert trusted_client_ip(req) == "198.51.100.5"  # the client-supplied left entry is ignored
    settings.TRUSTED_PROXY_COUNT = 0
    assert trusted_client_ip(req) == "10.0.0.2"


def test_throttle_cannot_be_dodged_by_email_case(client, user):
    for email in ["asha@example.com", "ASHA@example.com", "Asha@Example.com"] * 2:
        login(client, email, "wrong-password-123")
    assert login(client, "asha@EXAMPLE.com", PW).status_code == 429
