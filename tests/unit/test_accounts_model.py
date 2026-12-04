"""T-013: custom user, hashing, validators, settings."""

import pytest
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import RequestFactory

User = get_user_model()
pytestmark = pytest.mark.django_db


def test_auth_user_model_is_custom():
    assert settings.AUTH_USER_MODEL == "accounts.User"
    assert User.USERNAME_FIELD == "email"


def test_create_user_lowercases_email_and_hashes_with_argon2():
    u = User.objects.create_user("Asha@Example.COM ", "a-long-passphrase-42")
    assert u.email == "asha@example.com"
    assert u.password.startswith("argon2$")
    assert "a-long-passphrase-42" not in u.password


def test_email_unique_case_insensitive():
    User.objects.create_user("asha@example.com", "a-long-passphrase-42")
    with pytest.raises(IntegrityError):
        User.objects.create_user("ASHA@example.com", "a-long-passphrase-42")


def test_email_required():
    with pytest.raises(ValueError):
        User.objects.create_user("", "a-long-passphrase-42")


def test_authenticate_by_email():
    User.objects.create_user("asha@example.com", "a-long-passphrase-42")
    request = RequestFactory().post("/accounts/login/")
    ok = authenticate(request, username="asha@example.com", password="a-long-passphrase-42")
    assert ok is not None
    # pragma: allowlist nextline secret
    assert authenticate(request, username="asha@example.com", password="wrong") is None


def test_str_does_not_expose_email():
    u = User.objects.create_user("asha@example.com", "a-long-passphrase-42")
    assert "asha" not in str(u)


@pytest.mark.parametrize("pw", ["short1", "elevenchars", "password1234", "123456789012"])
def test_weak_passwords_rejected(pw):
    with pytest.raises(ValidationError):
        validate_password(pw)


def test_strong_password_accepted():
    validate_password("correct horse battery staple")


def test_min_length_is_12():
    with pytest.raises(ValidationError):
        validate_password("x7Kq-m2Lp9z")  # 11 chars
    validate_password("x7Kq-m2Lp9zA")  # 12 chars


def test_argon2_is_first_hasher():
    assert settings.PASSWORD_HASHERS[0].endswith("Argon2PasswordHasher")
