"""Audit receivers for events owned by other apps, so those apps need no edits (FR-21).

consent_given: a Consent row is created. login: Django's user_logged_in signal.
"""

from django.contrib.auth.signals import user_logged_in
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.profiles.models import Consent

from . import audit
from .models import AuditEvent


@receiver(post_save, sender=Consent, dispatch_uid="privacy_audit_consent")
def _consent_given(sender, instance, created, **kwargs):
    if created:
        audit.record(AuditEvent.CONSENT_GIVEN, user_id=instance.user_id, obj=instance)


@receiver(user_logged_in, dispatch_uid="privacy_audit_login")
def _login(sender, request, user, **kwargs):
    audit.record(AuditEvent.LOGIN, user=user, request=request)
