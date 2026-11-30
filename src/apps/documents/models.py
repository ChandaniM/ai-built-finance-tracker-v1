"""Stored upload (arch s.4 DOCUMENT). T-025: salary slips. The file lives under MEDIA_ROOT."""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.scoped import ScopedManager


class Document(models.Model):
    SALARY_SLIP = "salary_slip"
    KIND_CHOICES = [(SALARY_SLIP, "Salary slip")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    storage_key = models.CharField(max_length=80, unique=True)  # random name under MEDIA_ROOT
    sha256 = models.CharField(max_length=64)
    mime = models.CharField(max_length=100)  # sniffed from content, never from the filename
    size_bytes = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(default=timezone.now)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = ScopedManager()

    def __str__(self) -> str:
        return f"document#{self.pk}"
