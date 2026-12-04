"""T-017: password reset by email. Single use, expiring, same answer for any email."""

import re
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import PasswordResetToken

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
NEW = "purple monkey dishwasher lamp"


@pytest.fixture
def user():
    return User.objects.create_user("asha@example.com", PW)


@pytest.fixture
def client():
    return Client(enforce_csrf_checks=True)


def post(client, url, data):
    client.get(reverse("accounts:reset"))  # any form page sets the CSRF cookie
    return client.post(url, {**data, "csrfmiddlewaretoken": client.cookies["csrftoken"].value})


def ask(client, email):
    return post(client, reverse("accounts:reset"), {"email": email})


def reset_link():
    return re.search(r"https?://\S+/accounts/reset/[\w-]+/", mail.outbox[-1].body).group(0)


def path_of(link):
    return "/" + link.split("/", 3)[3]


def open_link(client, url):
    """Open the emailed link like a browser: GET, follow the redirect to the token-free URL."""
    r = client.get(url)
    assert r.status_code == 302 and r.url == "/accounts/reset/set-password/"
    return r.url


def test_reset_page_renders_and_login_links_to_it():
    c = Client()
    html = c.get(reverse("accounts:reset")).content.decode()
    assert '<label for="email">Email</label>' in html
    assert reverse("accounts:reset") in c.get(reverse("accounts:login")).content.decode()


def test_known_email_sends_one_mail(client, user):
    r = ask(client, "ASHA@example.com")
    assert r.status_code == 200
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["asha@example.com"]
    assert "30 minutes" in mail.outbox[0].body


def test_unknown_and_known_email_give_identical_response(client, user):
    known = ask(client, "asha@example.com")
    unknown = ask(Client(enforce_csrf_checks=True), "nobody@example.com")
    assert known.status_code == unknown.status_code == 200
    strip = lambda r, e: r.content.decode().replace(e, "EMAIL")  # noqa: E731
    strip_tokens = lambda t: re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", t)  # noqa: E731
    assert strip_tokens(strip(known, "asha@example.com")) == strip_tokens(
        strip(unknown, "nobody@example.com")
    )
    assert len(mail.outbox) == 1  # nothing sent for the unknown address


def test_inactive_user_gets_no_mail(client, user):
    user.is_active = False
    user.save()
    assert ask(client, "asha@example.com").status_code == 200
    assert len(mail.outbox) == 0


def test_invalid_email_format_shows_field_error(client):
    r = ask(client, "not-an-email")
    assert r.status_code == 400 and "Enter a valid email" in r.content.decode()


def test_resend_within_60s_is_silently_skipped_but_response_unchanged(client, user):
    ask(client, "asha@example.com")
    r = ask(client, "asha@example.com")
    assert r.status_code == 200
    assert len(mail.outbox) == 1


def test_full_reset_flow_sets_new_password_and_old_one_fails(client, user):
    ask(client, "asha@example.com")
    url = open_link(client, path_of(reset_link()))
    assert client.get(url).status_code == 200
    r = post(client, url, {"password": NEW})
    assert r.status_code == 302 and r.url == reverse("accounts:login")
    user.refresh_from_db()
    assert user.check_password(NEW) and not user.check_password(PW)
    assert user.password.startswith("argon2$")


def test_token_is_single_use(client, user):
    ask(client, "asha@example.com")
    link = path_of(reset_link())
    url = open_link(client, link)
    assert post(client, url, {"password": NEW}).status_code == 302
    assert client.get(url).status_code == 410  # session token cleared
    assert client.get(link).status_code == 410  # token spent
    other = Client(enforce_csrf_checks=True)
    # pragma: allowlist nextline secret
    assert post(other, url, {"password": "another long phrase here"}).status_code == 410
    user.refresh_from_db()
    assert user.check_password(NEW)


def test_expired_token_refused(client, user):
    ask(client, "asha@example.com")
    url = path_of(reset_link())
    open_link(client, url)  # opened while live, then it expires before the form is submitted
    PasswordResetToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert client.get(url).status_code == 410
    assert post(client, "/accounts/reset/set-password/", {"password": NEW}).status_code == 410
    user.refresh_from_db()
    assert user.check_password(PW)


def test_token_expires_after_30_minutes_exactly():
    u = User.objects.create_user("b@example.com", PW)
    PasswordResetToken.issue(u)
    t = PasswordResetToken.objects.get()
    assert timedelta(minutes=29, seconds=50) < t.expires_at - t.created_at <= timedelta(minutes=30)


def test_bogus_token_refused(client):
    assert client.get("/accounts/reset/not-a-real-token/").status_code == 410


def test_only_hash_is_stored(client, user):
    ask(client, "asha@example.com")
    raw = path_of(reset_link()).rstrip("/").rsplit("/", 1)[1]
    assert raw not in PasswordResetToken.objects.get().token_hash


def test_new_token_invalidates_older_one(client, user):
    ask(client, "asha@example.com")
    old = path_of(reset_link())
    PasswordResetToken.objects.update(created_at=timezone.now() - timedelta(minutes=5))
    ask(Client(enforce_csrf_checks=True), "asha@example.com")
    assert client.get(old).status_code == 410
    assert client.get(path_of(reset_link())).status_code == 302  # live: on to the token-free page


def test_weak_password_rejected_and_token_still_usable(client, user):
    ask(client, "asha@example.com")
    url = open_link(client, path_of(reset_link()))
    r = post(client, url, {"password": "short"})
    assert r.status_code == 400 and "at least 12 characters" in r.content.decode()
    assert post(client, url, {"password": NEW}).status_code == 302


def test_reset_ends_other_sessions(client, user):
    other = Client()
    other.force_login(user)
    assert "_auth_user_id" in other.session
    ask(client, "asha@example.com")
    url = open_link(client, path_of(reset_link()))
    post(client, url, {"password": NEW})
    assert other.get("/").status_code == 302  # no longer authenticated; sent to sign-in
    assert "/accounts/login/" in other.get("/").url


def test_reset_csrf_enforced(client, user):
    assert client.post(reverse("accounts:reset"), {"email": "asha@example.com"}).status_code == 403


def test_token_appears_in_path_only_once_then_page_is_token_free(client, user):
    ask(client, "asha@example.com")
    link = path_of(reset_link())
    token = link.rstrip("/").rsplit("/", 1)[1]
    r = client.get(link)
    assert r.status_code == 302 and token not in r.url
    page = client.get(r.url)
    assert page.status_code == 200 and token not in page.content.decode()


def test_set_password_url_without_a_session_token_is_refused(client):
    assert client.get("/accounts/reset/set-password/").status_code == 410
