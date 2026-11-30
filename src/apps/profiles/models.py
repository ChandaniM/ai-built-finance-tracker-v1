"""Consent record (arch s.4 CONSENT): who agreed, when, to which notice version."""

from django.conf import settings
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
