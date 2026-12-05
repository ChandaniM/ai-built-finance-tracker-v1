# Independent all-or-nothing check for T-101 (run: docker compose exec -T app python manage.py shell < this file).
# Uses a throwaway user and removes it through the app's delete-all logic at the end.
import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from apps.imports import bank_commit, services
from apps.imports.models import ImportBatch
from apps.ledger.models import Transaction
from apps.privacy.deletion import delete_account

U = get_user_model()
email = "qa-s9-py-%s@example.test" % uuid.uuid4().hex[:8]
u = U.objects.create_user(email=email, password=uuid.uuid4().hex + "Aa1!")


def mk(rows):
    b = ImportBatch.objects.create(user=u, kind="bank", status="previewed", source_format="csv",
                                   file_sha256=uuid.uuid4().hex + uuid.uuid4().hex[:32], rows=rows, row_count=len(rows))
    return b


def row(day, amt, desc="SHOP"):
    return {"date": "2026-03-%02d" % day, "direction": "out", "amount": str(amt), "description": desc}


def n():
    return Transaction.objects.unscoped().filter(user=u).count()


res = {}
try:
    # 1. normal: 4 rows; then overlap 2 old + 3 new
    b1 = mk([row(d, "10.00", "S%d" % d) for d in range(1, 5)])
    services.confirm_batch(u, b1.pk)
    res["after first import"] = n()
    b2 = mk([row(d, "10.00", "S%d" % d) for d in range(3, 8)])
    done = services.confirm_batch(u, b2.pk)
    res["overlap counts"] = done.commit_counts
    res["after overlap"] = n()

    # 2. failure after the first chunk: nothing from the batch survives
    old_chunk = bank_commit.CHUNK
    bank_commit.CHUNK = 2
    real = bank_commit._insert
    calls = {"n": 0}

    def flaky(chunk):
        calls["n"] += 1
        real(chunk)
        if calls["n"] == 2:
            raise RuntimeError("boom")

    bank_commit._insert = flaky
    b3 = mk([row(d, "20.00", "T%d" % d) for d in range(10, 16)])
    before = n()
    try:
        services.confirm_batch(u, b3.pk)
        res["chunk failure"] = "NO ERROR RAISED"
    except RuntimeError:
        res["chunk failure"] = "raised, rows before=%d after=%d (chunk calls %d)" % (before, n(), calls["n"])
    b3.refresh_from_db()
    res["chunk failure batch status"] = b3.status
    bank_commit._insert = real
    bank_commit.CHUNK = old_chunk

    # 3. race: a conflicting row appears after the duplicate check (stale new_rows) -> DB constraint -> rollback
    b4 = mk([row(d, "30.00", "R%d" % d) for d in range(20, 24)])
    txns = bank_commit.build_rows(b4)
    real_new = bank_commit.new_rows
    bank_commit.new_rows = lambda uid, t: t  # simulate the check having seen nothing
    Transaction.objects.unscoped().create(user=u, txn_date=txns[2].txn_date, amount=txns[2].amount,
                                          direction="out", type="expense", note=txns[2].note, source="import",
                                          dedupe_hash=txns[2].dedupe_hash)
    before = n()
    try:
        services.confirm_batch(u, b4.pk)
        res["race"] = "NO ERROR RAISED"
    except IntegrityError:
        res["race"] = "IntegrityError, rows before=%d after=%d" % (before, n())
    b4.refresh_from_db()
    res["race batch status"] = b4.status
    bank_commit.new_rows = real_new
finally:
    r = delete_account(u, None)
    res["cleanup"] = "rows_remaining=%s files_remaining=%s left=%d" % (r.rows_remaining, r.files_remaining, U.objects.filter(email=email).count())
for k, v in res.items():
    print("RESULT", k, "=>", v)
