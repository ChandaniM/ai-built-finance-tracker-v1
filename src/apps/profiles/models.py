"""Consent record (arch s.4 CONSENT): who agreed, when, to which notice version."""

import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.scoped import ScopedManager

# Bump when the privacy notice text changes materially; everyone is asked again (US-1).
NOTICE_VERSION = "2026-11-30.1"


class Consent(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    notice_version = models.CharField(max_length=32)
    given_at = models.DateTimeField(default=timezone.now)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    objects = ScopedManager()

    class Meta:
        ordering = ["-given_at"]

    def __str__(self) -> str:
        return f"consent#{self.pk}"


class Profile(models.Model):
    """Onboarding step 1 answers (arch s.4 PROFILE). Created ONLY after step 1 fully validates
    (FR-23: an under-18 attempt never creates a row).

    onboarding_step: 0 = not started (no row exists yet), 1 = step 1 saved, 2 = step 2 skipped
    (resume offered), 3 = step 2 finished.
    """

    STEP1_SAVED = 1
    STEP2_SKIPPED = 2
    STEP2_DONE = 3

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    name = models.CharField(max_length=100)
    age = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(18), MaxValueValidator(100)]
    )
    monthly_take_home = models.DecimalField(max_digits=14, decimal_places=2)
    annual_ctc = models.DecimalField(max_digits=14, decimal_places=2)
    # T-119: optional; bank credits containing this name are checked against the take-home.
    employer_name = models.CharField(max_length=100, blank=True, default="")
    onboarding_step = models.PositiveSmallIntegerField(default=STEP1_SAVED)
    created_at = models.DateTimeField(default=timezone.now)

    objects = ScopedManager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(age__gte=18, age__lte=100), name="profile_age_18_100"
            ),
            models.CheckConstraint(
                condition=models.Q(monthly_take_home__gt=0, annual_ctc__gt=0),
                name="profile_money_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"profile#{self.pk}"


def get_profile(user) -> Profile | None:
    return Profile.objects.for_user(user).first()


def current_consent(user) -> Consent | None:
    """The user's live consent to the CURRENT notice version, else None."""
    return (
        Consent.objects.for_user(user)
        .filter(notice_version=NOTICE_VERSION, withdrawn_at__isnull=True)
        .first()
    )


def has_consent(user) -> bool:
    return user.is_authenticated and current_consent(user) is not None


def record_consent(user) -> Consent:
    return Consent.objects.create(user=user, notice_version=NOTICE_VERSION)
