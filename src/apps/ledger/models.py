"""Ledger models (arch s.4): Category (T-028). Transaction is added by T-029."""

import uuid

from django.conf import settings
from django.db import models

from apps.core.scoped import ScopedManager

# T-028: default list is an ASSUMPTION the Owner accepted (AP-8, question 9). Display order.
DEFAULT_CATEGORIES = (
    "Food",
    "Housing",
    "Transport",
    "Utilities",
    "Shopping",
    "Health",
    "Entertainment",
    "Other",
)


class Category(models.Model):
    """One spending category owned by one user. Defaults are copied per user on first use
    (`services.ensure_default_categories`) so that T-104 (editable categories) can change them."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    name = models.CharField(max_length=50)
    is_default = models.BooleanField(default=False)
    position = models.PositiveSmallIntegerField(default=0)  # display order; "Other" stays last

    objects = ScopedManager()

    class Meta:
        ordering = ["position", "name"]
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="uniq_category_user_name"),
        ]
        verbose_name_plural = "categories"

    def __str__(self) -> str:
        return self.name
