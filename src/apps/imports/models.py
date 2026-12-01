"""Import batch (arch s.4 IMPORT_BATCH). T-034.

A batch is created when an upload parses (status `previewed`), holding the staged rows and the
original file's storage key. Confirm sets `committed` and deletes the original file; cancel sets
`cancelled`, deletes the file and drops the staged rows. Committing writes NOTHING to the ledger
until the ledger/import link is built (S4); the parsed rows stay on the batch as the only record.
"""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.scoped import ScopedManager


class ImportBatch(models.Model):
    BANK, SIP, STOCK = "bank", "sip", "stock"
    KIND_CHOICES = [(BANK, "Bank statement"), (SIP, "SIP statement"), (STOCK, "Stock holdings")]
    PREVIEWED, COMMITTED, CANCELLED, FAILED = "previewed", "committed", "cancelled", "failed"
    STATUS_CHOICES = [
        (PREVIEWED, "Previewed"),
        (COMMITTED, "Committed"),
        (CANCELLED, "Cancelled"),
        (FAILED, "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PREVIEWED)
    source_format = models.CharField(max_length=4)  # "csv" or "xlsx"
    file_sha256 = models.CharField(max_length=64)
    storage_key = models.CharField(max_length=80, blank=True)  # "" once the original is deleted
    column_mapping = models.JSONField(default=dict)
    rows = models.JSONField(default=list)  # staged / committed parsed rows (no file contents)
    row_errors = models.JSONField(default=list)
    row_count = models.PositiveIntegerField(default=0)  # good rows
    error_count = models.PositiveIntegerField(default=0)  # bad rows and column problems
    created_at = models.DateTimeField(default=timezone.now)
    committed_at = models.DateTimeField(null=True, blank=True)

    objects = ScopedManager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"import#{self.pk}"
