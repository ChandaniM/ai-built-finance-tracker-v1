"""T-101: partial unique constraint on (user, dedupe_hash) where the hash is non-empty.

Migration-safe: if earlier double uploads left rows sharing a hash, NO row is deleted. The
earliest row keeps its hash; each later copy gets the marker "dup-<its id>" (unique, so the
constraint can be added). `manage.py report_duplicate_imports` lists those rows afterwards."""

from django.db import migrations, models
from django.db.models import Count, Q

DUP_PREFIX = "dup-"


def mark_existing_duplicates(apps, schema_editor):
    Transaction = apps.get_model("ledger", "Transaction")
    groups = (
        Transaction.objects.exclude(dedupe_hash="")
        .values("user_id", "dedupe_hash")
        .annotate(n=Count("id"))
        .filter(n__gt=1)
    )
    for g in groups:
        ids = list(
            Transaction.objects.filter(user_id=g["user_id"], dedupe_hash=g["dedupe_hash"])
            .order_by("created_at", "id")
            .values_list("id", flat=True)
        )
        for pk in ids[1:]:
            Transaction.objects.filter(pk=pk).update(dedupe_hash=f"{DUP_PREFIX}{pk.hex}")


class Migration(migrations.Migration):
    dependencies = [("ledger", "0004_transaction_import_batch")]

    operations = [
        migrations.RunPython(mark_existing_duplicates, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="transaction",
            constraint=models.UniqueConstraint(
                fields=("user", "dedupe_hash"),
                condition=~Q(dedupe_hash=""),
                name="txn_user_dedupe_hash_uniq",
            ),
        ),
    ]
