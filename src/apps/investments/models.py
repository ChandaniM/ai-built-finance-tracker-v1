"""Holding (arch s.4 HOLDING): one SIP fund or stock a user owns, as of one date (T-042/T-043)."""

import uuid

from django.conf import settings
from django.db import models

from apps.core.scoped import ScopedManager


class Holding(models.Model):
    MUTUAL_FUND, STOCK = "mutual_fund", "stock"
    ASSET_CHOICES = [(MUTUAL_FUND, "Mutual fund (SIP)"), (STOCK, "Stock")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    import_batch = models.ForeignKey(
        "imports.ImportBatch", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    asset_type = models.CharField(max_length=12, choices=ASSET_CHOICES)
    name_or_symbol = models.CharField(max_length=120)
    units_or_qty = models.DecimalField(max_digits=18, decimal_places=4)
    invested_amount = models.DecimalField(max_digits=14, decimal_places=2)
    current_value = models.DecimalField(max_digits=14, decimal_places=2)
    as_of_date = models.DateField()
    dedupe_hash = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ScopedManager()

    class Meta:
        ordering = ["asset_type", "name_or_symbol"]
        # Snapshots: one current row per holding (decisions.md); re-import replaces it.
        constraints = [
            models.UniqueConstraint(
                fields=["user", "asset_type", "name_or_symbol"], name="uniq_holding_per_user"
            )
        ]

    def __str__(self) -> str:
        return f"{self.asset_type}:{self.name_or_symbol}"
