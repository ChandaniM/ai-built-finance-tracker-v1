"""Audit log (arch s.4 AUDIT_EVENT, s.6; FR-21, FR-26).

Event names and ids ONLY. There is deliberately no field that could hold an amount, a file name
or an email. `user_id` is a plain integer, NOT a foreign key: the trail of a deletion must outlive
the user row (decisions.md 2026-12-01). Rows older than AUDIT_RETENTION_DAYS are purged.
"""

import uuid

from django.db import models
from django.utils import timezone


class AuditEvent(models.Model):
    CONSENT_GIVEN = "consent_given"
    LOGIN = "login"
    SLIP_DELETE = "slip_delete"
    EXPORT = "export"
    DELETE_ALL = "delete_all"
    ACCOUNT_DELETE = "account_delete"
    ADMIN_VIEW = "admin_view"
    PROFILE_EDIT = "profile_edit"
    CATEGORY_CHANGE = "category_change"
    SALARY_ACCEPT = "salary_accept"
    SALARY_REJECT = "salary_reject"
    HOLDING_DELETE = "holding_delete"
    ACTION_CHOICES = [
        (CONSENT_GIVEN, "Consent given"),
        (LOGIN, "Login"),
        (SLIP_DELETE, "Salary slip deleted"),
        (EXPORT, "Export"),
        (DELETE_ALL, "Delete all data"),
        (ACCOUNT_DELETE, "Account deleted"),
        (ADMIN_VIEW, "Admin viewed user data"),
        (PROFILE_EDIT, "Profile details edited"),
        (CATEGORY_CHANGE, "Category changed"),
        (SALARY_ACCEPT, "Salary difference accepted"),
        (SALARY_REJECT, "Salary difference rejected"),
        (HOLDING_DELETE, "Holding removed (sold)"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.BigIntegerField(null=True, blank=True, db_index=True)  # the data subject
    actor_id = models.BigIntegerField(null=True, blank=True)  # admin who acted, if not the user
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    object_type = models.CharField(max_length=40, blank=True)  # model name, e.g. "Document"
    object_id = models.CharField(max_length=40, blank=True)  # an id, never a name or amount
    at = models.DateTimeField(default=timezone.now, db_index=True)
    ip_hash = models.CharField(max_length=64, blank=True)  # keyed hash; the raw IP is never stored

    class Meta:
        ordering = ["-at"]

    def __str__(self) -> str:
        return f"audit#{self.pk} {self.action}"
