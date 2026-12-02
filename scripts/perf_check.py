"""Repeatable performance check (T-063). Run INSIDE the app container, against the running app DB:

    docker compose exec -T app sh -c 'cd /app/src && python -' < scripts/perf_check.py

It seeds a throwaway user with 5,000 transactions, times the dashboard (in-process Django test
client, includes template render) and a 1,000-row CSV parse, prints the numbers, then deletes the
user (and, through cascades, everything seeded). The user is removed even if a step fails.
Prints no passwords. Numbers are from this machine and this DB only, not a production claim.
"""

import io
import os
import random
import statistics
import time
import uuid
from datetime import timedelta
from decimal import Decimal

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402
from django.utils import timezone  # noqa: E402

from apps.imports.parser import parse_statement  # noqa: E402
from apps.imports.safety import CheckedUpload  # noqa: E402
from apps.ledger.models import Transaction  # noqa: E402
from apps.profiles.models import Profile, record_consent  # noqa: E402

N_TXN = 5000
N_CSV = 1000
RUNS = 5


def seed(user) -> None:
    rnd = random.Random(42)  # noqa: S311 - fixed seed: same data every run
    today = timezone.localdate()
    rows = []
    for i in range(N_TXN):
        is_income = i % 25 == 0
        rows.append(
            Transaction(
                user=user,
                txn_date=today - timedelta(days=rnd.randint(0, 364)),
                amount=Decimal(rnd.randint(100, 500000)) / 100,
                direction="in" if is_income else "out",
                type="income" if is_income else "expense",
                note=f"perf {i}",
            )
        )
    Transaction.objects.unscoped().bulk_create(rows, batch_size=1000)


def csv_bytes() -> bytes:
    out = io.StringIO()
    out.write("Date,Description,Debit,Credit\n")
    today = timezone.localdate()
    for i in range(N_CSV):
        d = (today - timedelta(days=i % 300)).strftime("%d/%m/%Y")
        if i % 10 == 0:
            out.write(f"{d},SALARY {i},,{50000 + i}.00\n")
        else:
            out.write(f"{d},UPI SHOP {i},{100 + i}.50,\n")
    return out.getvalue().encode()


def timed(fn, runs=RUNS):
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    return times


def summary(label, times):
    print(
        f"{label}: runs={len(times)} median={statistics.median(times):.0f} ms "
        f"min={min(times):.0f} ms max={max(times):.0f} ms"
    )


def main() -> None:
    User = get_user_model()
    email = f"perf-{uuid.uuid4().hex[:10]}@example.com"
    user = User.objects.create_user(email, "perf-" + uuid.uuid4().hex)  # never printed
    try:
        record_consent(user)
        Profile.objects.create(
            user=user,
            name="Perf User",
            age=30,
            monthly_take_home=Decimal("85000"),
            annual_ctc=Decimal("1320000"),
            onboarding_step=Profile.STEP2_DONE,
        )
        t0 = time.perf_counter()
        seed(user)
        print(
            f"seeded {Transaction.objects.for_user(user).count()} transactions "
            f"in {(time.perf_counter() - t0) * 1000:.0f} ms"
        )

        client = Client(HTTP_HOST="localhost")
        client.force_login(user)
        first = client.get("/dashboard/")
        assert first.status_code == 200, first.status_code  # noqa: S101
        with CaptureQueriesContext(connection) as q:
            client.get("/dashboard/")
        print(f"dashboard queries per request: {len(q)}")
        summary("dashboard GET /dashboard/ (5,000 txns)", timed(lambda: client.get("/dashboard/")))

        data = csv_bytes()
        res = parse_statement(CheckedUpload(fmt="csv", data=data))
        print(
            f"csv parse check: data_rows={res.data_rows} parsed={len(res.rows)} "
            f"errors={res.error_count}"
        )
        assert res.data_rows == N_CSV, res.data_rows  # noqa: S101
        summary(
            "csv parse 1,000 rows",
            timed(lambda: parse_statement(CheckedUpload(fmt="csv", data=data))),
        )
    finally:
        uid = user.pk
        user.delete()
        left = Transaction.objects.unscoped().filter(user_id=uid).count()
        gone = not User.objects.filter(pk=uid).exists()
        print(f"cleanup: user deleted={gone}, leftover transactions={left}")


main()
