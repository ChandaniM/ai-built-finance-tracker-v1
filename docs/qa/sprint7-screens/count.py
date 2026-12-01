import os
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db import connection
from django.utils import timezone

EMAIL = os.environ.get("QA_EMAIL", "")
MARK = os.environ.get("QA_MARK", "")
User = get_user_model()
u = User.objects.filter(email__iexact=EMAIL).first()
uid = u.pk if u else None
print("USER_ROW_EXISTS", bool(u), "id", uid)
cur = connection.cursor()
cur.execute("select table_name from information_schema.tables where table_schema='public' order by 1")
tables = [r[0] for r in cur.fetchall()]
total = 0
for t in tables:
    if t == "privacy_auditevent":
        continue
    cur.execute(
        "select column_name from information_schema.columns where table_name=%s and table_schema='public'",
        [t],
    )
    cols = [r[0] for r in cur.fetchall()]
    n_user = 0
    if uid is not None:
        for c in ("user_id", "owner_id", "id") if t == "accounts_user" else ("user_id", "owner_id"):
            if c in cols:
                cur.execute(f'select count(*) from "{t}" where "{c}"=%s', [uid])
                n_user += cur.fetchone()[0]
    cur.execute(f'select count(*) from "{t}" x where x::text ilike %s or x::text ilike %s', ["%" + EMAIL + "%", "%" + MARK + "%"])
    n_txt = cur.fetchone()[0]
    total += n_user + n_txt
    if n_user or n_txt:
        print("  LEFT", t, "by_user_id", n_user, "text_match", n_txt)
print("TABLES_SCANNED", len(tables), "TOTAL_ROWS_LEFT", total)
sessions = 0
for s in Session.objects.filter(expire_date__gt=timezone.now()):
    if str(s.get_decoded().get("_auth_user_id")) == str(uid):
        sessions += 1
print("LIVE_SESSIONS", sessions)
media = Path(settings.MEDIA_ROOT)
files = sorted(str(p.relative_to(media)) for p in media.rglob("*") if p.is_file())
print("MEDIA_FILES_TOTAL", len(files))
print("MEDIA_FILES", files)
if uid is not None:
    pass
