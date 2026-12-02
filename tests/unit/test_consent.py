"""T-019: consent screen, privacy notice, recorded consent. Entry blocked until accepted."""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.profiles.models import NOTICE_VERSION, Consent, current_consent, record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"


@pytest.fixture
def user():
    return User.objects.create_user("asha@example.com", PW)


@pytest.fixture
def client(user):
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    return c


def agree(client, data=None):
    client.get(reverse("profiles:consent"))
    payload = {"csrfmiddlewaretoken": client.cookies["csrftoken"].value, **(data or {})}
    return client.post(reverse("profiles:consent"), payload)


def test_consent_screen_matches_prototype_states(client):
    html = client.get(reverse("profiles:consent")).content.decode()
    assert "How we handle your data" in html
    assert "Agree and continue" in html and "No thanks" in html
    assert '<label for="consent">I have read the privacy notice' in html
    assert "<aside" not in html  # flat shell, no navigation before consent
    assert 'type="checkbox"' in html and "checked" not in html.split('id="consent"')[1][:40]


def test_notice_states_14_day_backup_retention(client):
    html = client.get(reverse("profiles:consent")).content.decode()
    assert "up to 14 days" in html
    assert "at most 14 days later" in html


def test_new_user_without_consent_is_sent_to_consent_screen(client):
    r = client.get("/")
    assert r.status_code == 302 and r.url == reverse("profiles:consent")


def test_signup_then_verify_then_login_lands_on_consent_screen():
    """T-108 flow: sign-up -> check email -> verify link -> sign in -> consent gate."""
    import re

    from django.core import mail

    c = Client()
    r = c.post(reverse("accounts:signup"), {"email": "new@example.com", "password": PW})
    assert r.status_code == 302 and r.url == reverse("accounts:check_email")
    assert "Check your email to continue" in c.get(r.url).content.decode()
    assert c.get("/").status_code == 302 and "/accounts/login/" in c.get("/")["Location"]
    link = re.search(r"https?://\S+(/accounts/verify/[\w-]+/)", mail.outbox[-1].body).group(1)
    assert c.get(link).status_code == 200
    r = c.post(reverse("accounts:login"), {"username": "new@example.com", "password": PW})
    assert r.status_code == 302
    r = c.get("/")  # signed in, but no consent yet: the gate sends them to the consent screen
    assert r.status_code == 302 and r.url == reverse("profiles:consent")
    assert Consent.objects.unscoped().count() == 0


def test_submitting_without_ticking_shows_error_and_records_nothing(client, user):
    r = agree(client)
    assert r.status_code == 400
    assert "Tick the box to agree before you continue" in r.content.decode()
    assert not Consent.objects.unscoped().exists()
    assert client.get("/").status_code == 302  # still blocked


def test_agreeing_records_time_and_version_and_unblocks(client, user):
    r = agree(client, {"consent": "on"})
    assert r.status_code == 302 and r.url == "/"
    c = Consent.objects.for_user(user).get()
    assert c.notice_version == NOTICE_VERSION and c.given_at is not None
    assert c.withdrawn_at is None
    # no longer blocked by consent; with no profile yet, "/" resumes onboarding at step 1 (T-027)
    r = client.get("/")
    assert r.status_code == 302 and r.url == reverse("profiles:step1")
    assert client.get(reverse("profiles:step1")).status_code == 200


def test_agreeing_twice_does_not_add_a_second_record(client, user):
    agree(client, {"consent": "on"})
    agree(client, {"consent": "on"})
    assert Consent.objects.for_user(user).count() == 1


def test_consent_to_an_old_notice_version_asks_again(client, user):
    Consent.objects.create(user=user, notice_version="1999.1")
    assert current_consent(user) is None
    assert client.get("/").status_code == 302


def test_withdrawn_consent_blocks(client, user):
    c = record_consent(user)
    from django.utils import timezone

    c.withdrawn_at = timezone.now()
    c.save()
    assert client.get("/").status_code == 302


def test_declined_page_has_back_and_sign_out(client):
    html = client.get(reverse("profiles:declined")).content.decode()
    assert "No problem" in html and "Go back" in html and "Sign out" in html
    assert "we haven&#x27;t" in html or "we haven't" in html


def test_declining_stores_nothing(client, user):
    client.get(reverse("profiles:declined"))
    assert not Consent.objects.unscoped().exists()
    assert client.get("/").status_code == 302


def test_consent_screen_needs_login():
    r = Client().get(reverse("profiles:consent"))
    assert r.status_code == 302 and r.url.startswith(reverse("accounts:login"))


def test_consent_post_needs_csrf(client):
    assert client.post(reverse("profiles:consent"), {"consent": "on"}).status_code == 403
