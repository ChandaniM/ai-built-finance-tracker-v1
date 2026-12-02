"""Custom user (email is the login) and single-use email verification tokens."""

import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def _create(self, email: str, password: str | None, **extra):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    @classmethod
    def normalize_email(cls, email):
        # Emails are compared case-insensitively: store the whole address lower-cased.
        return (email or "").strip().lower()

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._create(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email address", max_length=254, unique=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        constraints = [models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_uniq")]

    def __str__(self) -> str:
        return f"user#{self.pk}"  # never put the email in logs or reprs

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class EmailVerificationToken(models.Model):
    """Only the SHA-256 of the token is stored, so a database leak does not leak live links."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"verification-token#{self.pk}"

    @classmethod
    def issue(cls, user: User) -> str:
        """Create a token (invalidating older unused ones) and return the raw value once."""
        cls.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        raw = secrets.token_urlsafe(32)
        cls.objects.create(
            user=user,
            token_hash=hash_token(raw),
            expires_at=timezone.now() + timedelta(hours=settings.EMAIL_VERIFY_HOURS),
        )
        return raw

    @classmethod
    def consume(cls, raw: str) -> User | None:
        """Mark the token used and the user verified. None if unknown, used or expired."""
        updated = cls.objects.filter(
            token_hash=hash_token(raw), used_at__isnull=True, expires_at__gt=timezone.now()
        ).update(used_at=timezone.now())  # atomic: only one request can win
        if not updated:
            return None
        token = cls.objects.select_related("user").get(token_hash=hash_token(raw))
        if token.user.email_verified_at is None:
            token.user.email_verified_at = timezone.now()
            token.user.save(update_fields=["email_verified_at"])
        return token.user


class SignupAttempt(models.Model):
    """One row per sign-up form submission, for the per-IP and per-email limits (T-108).

    Counts every valid-looking submission whether or not the email is registered, so the
    limit itself reveals nothing. Only keyed hashes are stored (never the IP or email); rows
    older than a day are deleted on the next attempt. Not user-owned data (no user link).
    """

    ip_hash = models.CharField(max_length=64, db_index=True)
    email_hash = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    def __str__(self) -> str:
        return f"signup-attempt#{self.pk}"


class PasswordResetToken(models.Model):
    """Same design as the verification token: hash only, expiring, single use (T-017)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"reset-token#{self.pk}"

    @classmethod
    def recently_issued(cls, user: User) -> bool:
        since = timezone.now() - timedelta(seconds=settings.PASSWORD_RESET_RESEND_SECONDS)
        return cls.objects.filter(user=user, created_at__gt=since).exists()

    @classmethod
    def issue(cls, user: User) -> str:
        """Create a token (invalidating older unused ones) and return the raw value once."""
        cls.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        raw = secrets.token_urlsafe(32)
        cls.objects.create(
            user=user,
            token_hash=hash_token(raw),
            expires_at=timezone.now() + timedelta(minutes=settings.PASSWORD_RESET_MINUTES),
        )
        return raw

    @classmethod
    def lookup(cls, raw: str) -> "PasswordResetToken | None":
        """The live token for this raw value without using it, or None."""
        return (
            cls.objects.select_related("user")
            .filter(token_hash=hash_token(raw), used_at__isnull=True, expires_at__gt=timezone.now())
            .first()
        )

    @classmethod
    def consume(cls, raw: str) -> User | None:
        """Atomically mark used. None if unknown, used or expired: only one request can win."""
        updated = cls.objects.filter(
            token_hash=hash_token(raw), used_at__isnull=True, expires_at__gt=timezone.now()
        ).update(used_at=timezone.now())
        if not updated:
            return None
        return cls.objects.select_related("user").get(token_hash=hash_token(raw)).user
