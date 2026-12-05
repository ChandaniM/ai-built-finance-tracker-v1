"""T-101 (FR-11, US-2): duplicate uploads are detected and never double counted."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse

from apps.imports.models import ImportBatch
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
HEAD = "Date,Description,Debit,Credit,Balance\n"


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def make_client(email="dd@example.com"):
    user = User.objects.create_user(email, PW)
    record_consent(user)
    client = Client()
    client.force_login(user)
    return client, user


def csv_for(days, amount="10.00"):
    """One debit per day in March 2026, distinct descriptions."""
    lines = [f"{d:02d}/03/2026,SHOP NUMBER {d},{amount},,0.00" for d in days]
    return (HEAD + "\n".join(lines) + "\n").encode()


def stage(client, user, data):
    client.post(reverse("imports:index"), {"statement": SimpleUploadedFile("s.csv", data)})
    return ImportBatch.objects.for_user(user).get(status=ImportBatch.PREVIEWED)


def preview_html(client, batch):
    r = client.get(reverse("imports:preview", args=[batch.pk]))
    assert r.status_code == 200
    return r.content.decode()


def confirm(client, batch):
    return client.post(
        reverse("imports:bank_confirm", args=[batch.pk]), {"acknowledge_skip": "on"}, follow=True
    )


def count(user):
    return Transaction.objects.for_user(user).count()


def test_same_file_twice_adds_zero_rows_and_warns():
    client, user = make_client()
    data = csv_for(range(1, 6))
    confirm(client, stage(client, user, data))
    assert count(user) == 5
    second = stage(client, user, data)
    html = preview_html(client, second)
    assert 'id="same-file-warning"' in html and "already imported this exact file" in html
    assert "5 rows already imported" in html
    r = confirm(client, second)
    assert count(user) == 5
    assert "Imported 0 rows" in r.content.decode()
    assert "Skipped 5 already imported (duplicate) rows" in r.content.decode()


def test_first_upload_shows_no_warning():
    client, user = make_client()
    html = preview_html(client, stage(client, user, csv_for(range(1, 4))))
    assert "same-file-warning" not in html and "already-imported" not in html


def test_overlapping_statements_add_only_new_rows():
    client, user = make_client()
    confirm(client, stage(client, user, csv_for(range(1, 21))))  # days 1-20
    assert count(user) == 20
    second = stage(client, user, csv_for(range(15, 31)))  # days 15-30: 6 overlap, 10 new
    html = preview_html(client, second)
    assert "6 rows already imported" in html and "same-file-warning" not in html
    r = confirm(client, second)
    assert count(user) == 30
    assert "Imported 10 rows" in r.content.decode()
    assert "Skipped 6 already imported" in r.content.decode()


def test_genuine_repeat_rows_inside_one_file_are_kept_and_not_redone():
    client, user = make_client()
    twice = (HEAD + "01/03/2026,COFFEE,3.00,,0\n01/03/2026,COFFEE,3.00,,0\n").encode()
    confirm(client, stage(client, user, twice))
    assert count(user) == 2
    thrice = (HEAD + "01/03/2026,COFFEE,3.00,,0\n" * 3).encode()
    confirm(client, stage(client, user, thrice))
    assert count(user) == 3  # only the third coffee is new


def test_manual_expense_is_never_a_duplicate():
    client, user = make_client()
    Transaction.objects.unscoped().create(
        user=user, txn_date="2026-03-01", amount=Decimal("10.00"), note="SHOP NUMBER 1"
    )
    Transaction.objects.unscoped().create(
        user=user, txn_date="2026-03-01", amount=Decimal("10.00"), note="SHOP NUMBER 1"
    )  # two manual rows with empty hashes: allowed by the constraint
    batch = stage(client, user, csv_for([1]))
    assert "already-imported" not in preview_html(client, batch)
    confirm(client, batch)
    assert count(user) == 3


def test_other_users_rows_do_not_count_as_duplicates():
    a, ua = make_client("a@example.com")
    b, ub = make_client("b@example.com")
    data = csv_for(range(1, 4))
    confirm(a, stage(a, ua, data))
    batch_b = stage(b, ub, data)
    html = preview_html(b, batch_b)
    assert "same-file-warning" not in html and "already-imported" not in html
    confirm(b, batch_b)
    assert count(ua) == 3 and count(ub) == 3


def test_all_or_nothing_still_holds(monkeypatch):
    client, user = make_client()
    confirm(client, stage(client, user, csv_for(range(1, 4))))
    second = stage(client, user, csv_for(range(1, 8)))
    from apps.imports import bank_commit

    calls = {"n": 0}
    real = bank_commit._insert

    def flaky(chunk):
        calls["n"] += 1
        real(chunk)
        raise RuntimeError("boom")

    monkeypatch.setattr(bank_commit, "_insert", flaky)
    client.raise_request_exception = False
    r = client.post(reverse("imports:bank_confirm", args=[second.pk]), {"acknowledge_skip": "on"})
    assert r.status_code == 500
    assert count(user) == 3
    second.refresh_from_db()
    assert second.status == ImportBatch.PREVIEWED


def test_overlapping_confirm_race_gives_friendly_message_not_500(monkeypatch):
    """Simulated race: the duplicate check sees a stale ledger (rows 1-3 not there yet), so the
    insert hits the DB unique index. Expect a message, a clean rollback, batch still previewed."""
    client, user = make_client()
    confirm(client, stage(client, user, csv_for(range(1, 4))))  # "the other import"
    second = stage(client, user, csv_for(range(1, 8)))
    from apps.imports import bank_commit

    monkeypatch.setattr(bank_commit, "new_rows", lambda user_id, txns: txns)  # stale snapshot
    r = client.post(
        reverse("imports:bank_confirm", args=[second.pk]), {"acknowledge_skip": "on"}, follow=True
    )
    assert r.status_code == 200
    assert r.redirect_chain[-1][0] == reverse("imports:preview", args=[second.pk])
    texts = [str(m) for m in r.context["messages"]]
    assert "Another import just added some of these rows. Please review the preview again." in texts
    assert count(user) == 3  # nothing from the second batch
    second.refresh_from_db()
    assert second.status == ImportBatch.PREVIEWED and second.storage_key


def test_db_rejects_same_hash_for_same_user_but_allows_blank_and_other_user():
    _, u1 = make_client("u1@example.com")
    _, u2 = make_client("u2@example.com")
    mk = lambda u, h: Transaction.objects.unscoped().create(  # noqa: E731
        user=u, txn_date="2026-03-01", amount=Decimal("1.00"), dedupe_hash=h
    )
    mk(u1, "h" * 64)
    mk(u2, "h" * 64)
    mk(u1, "")
    mk(u1, "")
    with pytest.raises(IntegrityError), transaction.atomic():
        mk(u1, "h" * 64)


def test_report_command_lists_but_does_not_delete():
    from io import StringIO

    from django.core.management import call_command

    _, u = make_client("rep@example.com")
    Transaction.objects.unscoped().create(
        user=u, txn_date="2026-03-01", amount=Decimal("1.00"), dedupe_hash="dup-" + "a" * 32
    )
    out = StringIO()
    call_command("report_duplicate_imports", stdout=out)
    assert "Total possible duplicate rows: 1" in out.getvalue()
    assert "Nothing was changed" in out.getvalue()
    assert Transaction.objects.for_user(u).count() == 1


def test_migration_marks_old_duplicates_without_deleting():
    import importlib

    mod = importlib.import_module("apps.ledger.migrations.0005_transaction_dedupe_unique")
    _, u = make_client("mig@example.com")
    # Simulate pre-constraint data by creating rows with distinct hashes, then forcing equal.
    rows = [
        Transaction.objects.unscoped().create(
            user=u, txn_date="2026-03-01", amount=Decimal("1.00"), dedupe_hash=f"x{i}"
        )
        for i in range(3)
    ]
    # Limit: the constraint now exists, so true duplicate groups cannot be created here. This
    # only proves the data step is a harmless no-op on clean data (not run against real dups).
    from django.db import connection
    from django.db.migrations.loader import MigrationLoader

    old = MigrationLoader(connection).project_state(("ledger", "0004_transaction_import_batch"))
    mod.mark_existing_duplicates(old.apps, None)
    assert Transaction.objects.for_user(u).count() == 3
    assert {r.pk for r in rows} == {t.pk for t in Transaction.objects.for_user(u)}
