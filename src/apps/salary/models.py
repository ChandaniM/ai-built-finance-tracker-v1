"""Salary verification (T-119): one row per imported credit that looks like the user's salary.

`difference` is credited amount minus the profile take-home (signed; 0 when verified). The
month is the transaction's own date. Nothing here is ever logged with its amount.
"""

import uuid

from django.conf import settings
from django.db import models

from apps.core.scoped import ScopedManager


class SalaryMatch(models.Model):
    VERIFIED = "verified"
    DIFFERS = "differs"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    STATUS_CHOICES = [
        (VERIFIED, "Verified"),
        (DIFFERS, "Differs"),
        (ACCEPTED, "Accepted"),
        (REJECTED, "Rejected"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    transaction = models.OneToOneField(
        "ledger.Transaction", on_delete=models.CASCADE, related_name="+"
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    difference = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ScopedManager()

    class Meta:
        ordering = ["-transaction__txn_date", "-created_at"]

    def __str__(self) -> str:
        return f"salarymatch#{self.pk}"  # never amounts: they must not reach logs
