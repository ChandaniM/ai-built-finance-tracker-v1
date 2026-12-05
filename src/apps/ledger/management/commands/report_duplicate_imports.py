"""T-101 data check: report imported ledger rows that were double counted before dedupe existed.
Read-only: never deletes or changes anything. Prints counts per user id, no amounts or notes."""

from django.core.management.base import BaseCommand
from django.db.models import Count

from apps.ledger.models import Transaction


class Command(BaseCommand):
    help = "Report earlier duplicate imported rows (marked dup-*) and any live hash collisions."

    def handle(self, *args, **opts):
        t = Transaction.objects.unscoped()
        marked = t.filter(dedupe_hash__startswith="dup-").values("user_id").annotate(n=Count("id"))
        live = (
            t.exclude(dedupe_hash="")
            .values("user_id", "dedupe_hash")
            .annotate(n=Count("id"))
            .filter(n__gt=1)
        )
        total = 0
        for row in marked:
            total += row["n"]
            self.stdout.write(f"user {row['user_id']}: {row['n']} earlier duplicate row(s) marked")
        for row in live:
            total += row["n"] - 1
            self.stdout.write(f"user {row['user_id']}: {row['n']} rows share one fingerprint")
        self.stdout.write(f"Total possible duplicate rows: {total}. Nothing was changed.")
