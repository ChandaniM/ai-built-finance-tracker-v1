"""QA S5 seed/cleanup for throwaway users (tester only). Run in the test container:
   cd /work/src && python /work/docs/qa/sprint5-screens/seed.py seed|cleanup|perf
Hand calculations are in docs/qa/test-report-sprint5.md."""

import os
import random
import sys
from datetime import date, timedelta
from decimal import Decimal as D

sys.path.insert(0, "/work/src")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
import django  # noqa: E402

django.setup()
from django.contrib.auth import get_user_model  # noqa: E402

from apps.ledger.models import Transaction  # noqa: E402
from apps.profiles.models import Profile, record_consent  # noqa: E402

User = get_user_model()
PW = "qa-s5-correct-horse-battery"
EMAILS = ["qa.s5.main@example.com", "qa.s5.empty@example.com", "qa.s5.perf@example.com"]


def mk(email, name, step):
    from django.utils import timezone

    u = User.objects.create_user(email, PW)
    u.email_verified_at = timezone.now()
    u.save()
    record_consent(u)
    Profile.objects.create(
        user=u, name=name, age=30, monthly_take_home=D("100000"), annual_ctc=D("1500000"),
        onboarding_step=step,
    )
    return u


def add(u, when, amount, kind, note=""):
    Transaction.objects.create(
        user=u, txn_date=when, amount=D(amount), type=kind, note=note,
        direction="in" if kind == "income" else "out",
    )


def seed():
    u = mk(EMAILS[0], "Meera Qa", Profile.STEP2_DONE)
    # Oct 2026: deficit month
    add(u, date(2026, 10, 1), "60000.00", "income", "salary")
    add(u, date(2026, 10, 15), "1499.50", "income", "refund")
    add(u, date(2026, 10, 5), "45000.00", "expense")
    add(u, date(2026, 10, 20), "21234.75", "expense")
    add(u, date(2026, 10, 31), "9999.99", "expense")  # last day of Oct
    add(u, date(2026, 10, 10), "15000.00", "transfer")
    add(u, date(2026, 10, 12), "20000.00", "investment")
    # Nov 2026
    add(u, date(2026, 11, 1), "120000.00", "income", "salary on first day")
    add(u, date(2026, 11, 28), "312.40", "income", "interest")
    add(u, date(2026, 11, 3), "33333.33", "expense")
    add(u, date(2026, 11, 14), "4444.44", "expense")
    add(u, date(2026, 11, 30), "1000.01", "expense")  # last day of Nov
    add(u, date(2026, 11, 6), "50000.00", "transfer")
    add(u, date(2026, 11, 7), "25000.00", "investment")
    # Dec 2026 (current month, today is 2026-12-02)
    add(u, date(2026, 12, 1), "1234567.89", "income", "large")
    add(u, date(2026, 12, 2), "105000.00", "expense")
    add(u, date(2026, 12, 2), "5000.00", "investment")
    mk(EMAILS[1], "Empty Qa", Profile.STEP2_SKIPPED)
    print("seeded main + empty")


def perf():
    u = mk(EMAILS[2], "Perf Qa", Profile.STEP2_DONE)
    rnd = random.Random(11)
    rows = []
    for i in range(5000):
        kind = ("income", "expense", "expense", "expense", "transfer", "investment")[i % 6]
        rows.append(
            Transaction(
                user=u, txn_date=date(2026, 12, 2) - timedelta(days=rnd.randint(0, 720)),
                amount=D(rnd.randint(100, 9000000)) / 100, type=kind,
                direction="in" if kind == "income" else "out",
            )
        )
    Transaction.objects.unscoped().bulk_create(rows)
    print("perf rows", Transaction.objects.unscoped().filter(user=u).count())


def cleanup():
    # The live DB lacks investments_holding (another developer's table, not migrated), so
    # User.delete() cascades fail. Delete by FK introspection instead (FKs are deferred).
    from django.db import connection, transaction

    ids = [str(i) for i in User.objects.filter(email__in=EMAILS).values_list("id", flat=True)]
    n = len(ids)
    if ids:
        with connection.cursor() as cur, transaction.atomic():
            cur.execute(
                "SELECT cl.relname, a.attname FROM pg_constraint c "
                "JOIN pg_class cl ON cl.oid=c.conrelid "
                "JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=c.conkey[1] "
                "WHERE c.contype='f' AND c.confrelid='accounts_user'::regclass"
            )
            for table, col in cur.fetchall():
                cur.execute(f'DELETE FROM "{table}" WHERE "{col}" = ANY(%s::bigint[])', [ids])
            cur.execute("DELETE FROM accounts_user WHERE id = ANY(%s::bigint[])", [ids])
    left = User.objects.filter(email__startswith="qa.s5.").count()
    print("deleted users", n, "remaining qa.s5 users", left)


{"seed": seed, "perf": perf, "cleanup": cleanup}[sys.argv[1]]()
