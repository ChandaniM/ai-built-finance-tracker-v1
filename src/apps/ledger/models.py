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


class Transaction(models.Model):
    """Arch s.4 TRANSACTION. T-029 only writes manual expenses (type expense, direction out,
    source manual). Import fields (account_last4, dedupe_hash) are kept for Track B; the
    import_batch link is NOT here: ImportBatch is Track B's model (see dev-A report)."""

    DIRECTION_CHOICES = [("in", "in"), ("out", "out")]
    TYPE_CHOICES = [
        ("expense", "expense"),
        ("income", "income"),
        ("transfer", "transfer"),
        ("investment", "investment"),
    ]
    SOURCE_CHOICES = [("manual", "manual"), ("import", "import")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    category = models.ForeignKey(
        # RESTRICT (not PROTECT): deleting a Category that still has expenses is refused, but
        # deleting the owning User cascades to both Transaction and Category cleanly.
        Category,
        null=True,
        blank=True,
        on_delete=models.RESTRICT,
        related_name="+",
    )
    txn_date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)  # always positive
    direction = models.CharField(max_length=3, choices=DIRECTION_CHOICES, default="out")
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default="expense")
    note = models.CharField(max_length=200, blank=True)
    account_last4 = models.CharField(max_length=4, blank=True)
    dedupe_hash = models.CharField(max_length=64, blank=True)
    source = models.CharField(max_length=6, choices=SOURCE_CHOICES, default="manual")
    # T-039: the import that wrote this row (null for manual rows). SET_NULL keeps ledger rows
    # if a batch record is ever removed; deleting the user still cascades to both.
    import_batch = models.ForeignKey(
        "imports.ImportBatch", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ScopedManager()

    class Meta:
        ordering = ["-txn_date", "-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="txn_amount_positive"),
            # T-101 (FR-11): one ledger row per user and import fingerprint. Manual rows have an
            # empty hash and are outside the rule.
            models.UniqueConstraint(
                fields=["user", "dedupe_hash"],
                condition=~models.Q(dedupe_hash=""),
                name="txn_user_dedupe_hash_uniq",
            ),
        ]
        indexes = [models.Index(fields=["user", "txn_date"], name="txn_user_date_idx")]

    def __str__(self) -> str:
        return f"transaction#{self.pk}"  # never amount or note: they must not reach logs
