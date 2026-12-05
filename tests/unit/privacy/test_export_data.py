"""T-106: export my data. Isolation, formula escaping, contents match the DB, audit row, headers."""

import csv
import io
import zipfile
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from apps.imports.models import ImportBatch
from apps.investments.models import Holding
from apps.ledger.models import Category, Transaction
from apps.privacy.export import safe_text
from apps.privacy.models import AuditEvent
from tests.unit.privacy.helpers import seed_user

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def do_export(user):
    client = Client()
    client.force_login(user)
    resp = client.post(reverse("privacy:export"))
    assert resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    files = {n: list(csv.reader(io.StringIO(zf.read(n).decode()))) for n in zf.namelist()}
    return resp, files


def test_zip_contents_match_the_database():
    user = seed_user("exp@example.com", with_staged_file=False)
    Holding.objects.create(
        user=user,
        asset_type=Holding.STOCK,
        name_or_symbol="ACME",
        units_or_qty=Decimal("2.5"),
        invested_amount=Decimal("1000"),
        current_value=Decimal("1100.5"),
        as_of_date="2026-11-30",
    )
    ImportBatch.objects.create(
        user=user, kind="bank", source_format="csv", file_sha256="0" * 64, rows=[{"x": 1}]
    )
    _, files = do_export(user)
    assert set(files) == {
        "profile.csv",
        "salary_matches.csv",  # T-119
        "transactions.csv",
        "holdings.csv",
        "categories.csv",
        "import_batches.csv",
    }
    assert files["profile.csv"][1] == ["Seed User", "30", "85000.00", "1320000.00", ""]
    tx = files["transactions.csv"]
    assert tx[0] == ["date", "type", "direction", "amount", "category", "note", "source"]
    assert len(tx) - 1 == Transaction.objects.for_user(user).count() == 3
    assert tx[1] == ["01/11/2026", "expense", "out", "100.00", "Food", "", "manual"]
    assert files["holdings.csv"][1] == [
        "stock",
        "ACME",
        "2.5000",
        "1000.00",
        "1100.50",
        "30/11/2026",
    ]
    assert files["categories.csv"][1][0] == "Food"
    batches = files["import_batches.csv"]
    assert batches[0][:5] == ["kind", "status", "source_format", "row_count", "error_count"]
    assert len(batches) == 2
    assert "rows" not in batches[0] and "file_sha256" not in batches[0]
    for rows in files.values():
        assert not any("₹" in c for r in rows for c in r)


def test_imported_rows_carry_source_and_category():
    user = seed_user("imp@example.com", with_staged_file=False)
    cat = Category.objects.for_user(user).get()
    Transaction.objects.create(
        user=user, category=cat, txn_date="2026-10-05", amount=Decimal("7.5"), source="import"
    )
    _, files = do_export(user)
    assert ["05/10/2026", "expense", "out", "7.50", "Food", "", "import"] in files[
        "transactions.csv"
    ]


def test_only_the_current_users_data_is_exported():
    a = seed_user("a-iso@example.com", with_staged_file=False)
    b = seed_user("b-iso@example.com", with_staged_file=False)
    Transaction.objects.create(
        user=a,
        category=Category.objects.for_user(a).get(),
        txn_date="2026-11-09",
        amount=Decimal("999"),
        note="only-a-secret-note",
    )
    resp, files = do_export(b)
    blob = resp.content
    assert b"only-a-secret-note" not in zipfile.ZipFile(io.BytesIO(blob)).read("transactions.csv")
    assert len(files["transactions.csv"]) - 1 == 3
    assert all("999.00" not in r for r in files["transactions.csv"])
    assert files["profile.csv"][1][0] == "Seed User"


@pytest.mark.parametrize(
    "payload",
    ['=HYPERLINK("http://evil.test","x")', "+cmd|' /C calc'!A0", "-2+3", "@SUM(1+1)", "\t=1+1"],
)
def test_formula_characters_are_escaped_in_every_text_column(payload):
    assert safe_text(payload) == "'" + payload
    user = seed_user("inj@example.com", with_staged_file=False)
    Category.objects.create(user=user, name=payload[:50], position=5)
    Transaction.objects.create(
        user=user,
        category=Category.objects.for_user(user).get(name=payload[:50]),
        txn_date="2026-11-09",
        amount=Decimal("1"),
        note=payload,
    )
    Holding.objects.create(
        user=user,
        asset_type=Holding.STOCK,
        name_or_symbol=payload,
        units_or_qty=Decimal("1"),
        invested_amount=Decimal("1"),
        current_value=Decimal("1"),
        as_of_date="2026-11-30",
    )
    user.profile.name = payload
    user.profile.save()
    _, files = do_export(user)
    for name, rows in files.items():
        for row in rows[1:]:
            for cell in row:
                assert not cell.startswith(("=", "+", "-", "@", "\t")), (name, cell)
    assert any(r[5] == "'" + payload for r in files["transactions.csv"][1:])
    assert files["holdings.csv"][1][1] == "'" + payload
    assert files["profile.csv"][1][0] == "'" + payload


def test_plain_text_is_not_altered():
    assert safe_text("Groceries - weekly") == "Groceries - weekly"
    assert safe_text("") == ""


def test_audit_event_has_no_amounts():
    user = seed_user("aud@example.com", with_staged_file=False)
    do_export(user)
    ev = AuditEvent.objects.get(user_id=user.pk, action=AuditEvent.EXPORT)
    assert ev.object_type == "" and ev.object_id == ""
    assert "100" not in f"{ev.object_type}{ev.object_id}"


def test_headers_attachment_and_no_cache():
    user = seed_user("hdr@example.com", with_staged_file=False)
    resp, _ = do_export(user)
    assert resp["Content-Disposition"].startswith("attachment;")
    assert resp["Content-Type"] == "application/zip"
    assert "no-store" in resp["Cache-Control"]


def test_guarded_get_refused_and_anonymous_redirected():
    user = seed_user("grd@example.com", with_staged_file=False)
    client = Client()
    client.force_login(user)
    assert client.get(reverse("privacy:export")).status_code == 405
    assert not AuditEvent.objects.filter(action=AuditEvent.EXPORT).exists()
    anon = Client().post(reverse("privacy:export"))
    assert anon.status_code == 302 and "login" in anon["Location"]


def test_account_page_has_the_export_button():
    user = seed_user("btn@example.com", with_staged_file=False)
    client = Client()
    client.force_login(user)
    html = client.get(reverse("privacy:account")).content.decode()
    assert reverse("privacy:export") in html and "Export my data" in html
