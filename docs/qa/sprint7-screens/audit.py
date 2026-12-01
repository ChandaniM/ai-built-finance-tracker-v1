import os

from apps.privacy.models import AuditEvent

uid = int(os.environ["QA_UID"])
for e in AuditEvent.objects.filter(user_id=uid).order_by("at"):
    print("AUDIT", {f.name: str(getattr(e, f.name)) for f in AuditEvent._meta.fields})
print("AUDIT_COUNT", AuditEvent.objects.filter(user_id=uid).count())
