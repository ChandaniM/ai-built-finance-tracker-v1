"""T-044 SIP and stock import end to end (DB-backed, through the real views).

Hand-calculated totals from tests/fixtures/README.md:
  SIP    invested 40,000.00, current 42,500.00, P/L +2,500.00, 2,500 / 40,000 = +6.25%
  stocks invested 19,641.50, current 19,251.75, P/L -389.75, 389.75 / 19,641.50 = -1.98%
Dashboard figures come from apps.dashboard.services.investments (the dashboard's own service).
"""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.dashboard import services as dash
from apps.imports.models import ImportBatch
from apps.imports.services import file_path
from apps.investments import commit
from apps.investments.models import Holding
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
D = Decimal
TODAY = date.today()


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


def make_client(email):
    user = User.objects.create_user(email, PW)
    record_consent(user)
    client = Client()
    client.force_login(user)
    return client, user


def upload(client, user, kind, name=None, data=None):
    if data is None:
        data = (FIXTURES / name).read_bytes()
    resp = client.post(
        reverse("imports:index"),
        {"kind": kind, "statement": SimpleUploadedFile(name or "f.csv", data)},
    )
    batch = ImportBatch.objects.for_user(user).filter(status=ImportBatch.PREVIEWED).first()
    return resp, batch


def confirm(client, batch, **post):
    return client.post(reverse("imports:holdings_confirm", args=[batch.pk]), post)


def all_time(user):
    return dash.investments(user, "all", TODAY.year, TODAY.month).all_time


@pytest.mark.parametrize("name", ["sip_holdings.csv", "sip_holdings.xlsx"])
def test_sip_import_matches_readme_totals(name):
    client, user = make_client(f"sip-{name[-4:]}@example.com")
    resp, batch = upload(client, user, "sip", name)
    assert resp.status_code == 302
    assert resp.url == reverse("imports:holdings_preview", args=[batch.pk])
    assert batch.kind == "sip"
    page = client.get(resp.url)
    assert page.status_code == 200 and b"as of" in page.content
    key = batch.storage_key
    assert file_path(key).exists()
    resp = confirm(client, batch, as_of_date=TODAY.isoformat())
    assert resp.status_code == 302 and resp.url == reverse("dashboard:investments")
    t = all_time(user)
    assert (t.invested, t.current, t.pl, t.pct) == (
        D("40000.00"),
        D("42500.00"),
        D("2500.00"),
        D("6.25"),
    )
    batch.refresh_from_db()
    assert batch.status == "committed" and batch.storage_key == ""
    assert not file_path(key).exists()
    held = Holding.objects.for_user(user)
    assert all(h.dedupe_hash and h.import_batch_id == batch.pk for h in held)
    assert client.get(reverse("dashboard:investments")).status_code == 200


@pytest.mark.parametrize("name", ["stock_holdings.csv", "stock_holdings.xlsx"])
def test_stock_import_matches_readme_totals(name):
    client, user = make_client(f"stock-{name[-4:]}@example.com")
    _, batch = upload(client, user, "stock", name)
    confirm(client, batch, as_of_date=TODAY.isoformat())
    t = all_time(user)
    assert (t.invested, t.current, t.pl, t.pct) == (
        D("19641.50"),
        D("19251.75"),
        D("-389.75"),
        D("-1.98"),
    )


def test_zero_invested_stock_imports_and_pct_is_none():
    client, user = make_client("zero@example.com")
    _, batch = upload(client, user, "stock", "stock_zero_invested.csv")
    confirm(client, batch, as_of_date=TODAY.isoformat())
    rows = {h.name_or_symbol: p for h, p in dash.investments(user, "all", 2026, 12).rows}
    assert rows["FAKEZ"].pct is None and rows["FAKEZ"].pl == D("250.00")  # 5 x 50.00


def test_date_required_when_file_has_none_and_nothing_imported_without_it():
    client, user = make_client("nodate@example.com")
    _, batch = upload(client, user, "sip", "sip_holdings.csv")
    for bad in ({}, {"as_of_date": "nonsense"}, {"as_of_date": "2999-01-01"}):
        resp = confirm(client, batch, **bad)
        assert resp.status_code == 302 and "holdings" in resp.url
    assert Holding.objects.for_user(user).count() == 0
    assert ImportBatch.objects.for_user(user).get(pk=batch.pk).status == "previewed"


def test_date_column_in_file_is_used_without_asking():
    client, user = make_client("col@example.com")
    data = (
        b"Fund Name,Units,Invested Amount,Current Value,As of date\nF,10,100.00,110.00,15/11/2026\n"
    )
    _, batch = upload(client, user, "sip", data=data)
    confirm(client, batch)  # no as_of_date posted
    assert Holding.objects.for_user(user).get().as_of_date == date(2026, 11, 15)


def test_reimport_replaces_and_older_file_does_not_overwrite():
    client, user = make_client("snap@example.com")
    head = b"Fund Name,Units,Invested Amount,Current Value,As of date\n"
    _, b1 = upload(client, user, "sip", data=head + b"F,10,100.00,110.00,01/11/2026\n")
    confirm(client, b1)
    _, b2 = upload(client, user, "sip", data=head + b"F,10,100.00,90.00,01/12/2026\n")
    confirm(client, b2)
    _, b3 = upload(client, user, "sip", data=head + b"F,10,100.00,500.00,01/10/2026\n")
    confirm(client, b3)
    h = Holding.objects.for_user(user).get()
    assert (h.current_value, h.as_of_date) == (D("90.00"), date(2026, 12, 1))


HEAD = b"Fund Name,Units,Invested Amount,Current Value,As of date\n"


def _flash(client):
    resp = client.get(reverse("dashboard:investments"))
    return " ".join(str(m) for m in resp.context["messages"])


def _seed_newer(client, user):
    _, b = upload(client, user, "sip", data=HEAD + b"A,1,10.00,11.00,01/12/2026\n")
    confirm(client, b)
    _, b = upload(client, user, "sip", data=HEAD + b"B,1,10.00,11.00,01/12/2026\n")
    confirm(client, b)
    client.get(reverse("dashboard:investments"))  # drain seed messages


def test_message_all_rows_skipped_is_plain_and_not_a_success():
    client, user = make_client("allskip@example.com")
    _seed_newer(client, user)
    _, b = upload(
        client,
        user,
        "sip",
        data=HEAD + b"A,1,10.00,99.00,01/10/2026\nB,1,10.00,99.00,01/10/2026\n",
    )
    resp = confirm(client, b)
    text = _flash(client)
    assert resp.status_code == 302
    assert "Nothing was imported" in text and "all 2 holdings" in text
    assert "Imported" not in text
    assert {h.current_value for h in Holding.objects.for_user(user)} == {D("11.00")}


def test_message_some_rows_skipped_gives_counts():
    client, user = make_client("someskip@example.com")
    _seed_newer(client, user)
    data = (
        HEAD
        + b"A,1,10.00,99.00,01/10/2026\nB,1,10.00,50.00,02/12/2026\nC,1,10.00,5.00,02/12/2026\n"
    )
    _, b = upload(client, user, "sip", data=data)
    confirm(client, b)
    text = _flash(client)
    assert "1 updated, 1 added, 1 skipped because newer data already exists" in text
    assert "Imported" not in text


def test_message_none_skipped_has_no_skip_wording():
    client, user = make_client("noneskip@example.com")
    _, b = upload(
        client, user, "sip", data=HEAD + b"A,1,10.00,11.00,01/12/2026\nB,1,1.00,2.00,01/12/2026\n"
    )
    confirm(client, b)
    text = _flash(client)
    assert "2 added" in text and "skipped" not in text


def test_problem_rows_need_the_acknowledgement():
    client, user = make_client("ack@example.com")
    data = b"Symbol,Quantity,Buy Price,Current Price\nA,1,10.00,12.00\nB,x,10.00,12.00\n"
    _, batch = upload(client, user, "stock", data=data)
    confirm(client, batch, as_of_date=TODAY.isoformat())
    assert Holding.objects.for_user(user).count() == 0
    resp = confirm(client, batch, as_of_date=TODAY.isoformat(), acknowledge_skip="1")
    assert resp.status_code == 302
    assert [h.name_or_symbol for h in Holding.objects.for_user(user)] == ["A"]


def test_commit_is_all_or_nothing_and_keeps_file(monkeypatch):
    client, user = make_client("atomic@example.com")
    _, batch = upload(client, user, "sip", "sip_holdings.csv")
    real, calls = commit.upsert_holding, []

    def boom(*a, **kw):
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("forced failure after two rows were written")
        return real(*a, **kw)

    monkeypatch.setattr(commit, "upsert_holding", boom)
    client.raise_request_exception = False
    resp = confirm(client, batch, as_of_date=TODAY.isoformat())
    assert resp.status_code == 500 and len(calls) == 3
    assert Holding.objects.for_user(user).count() == 0
    batch.refresh_from_db()
    assert batch.status == "previewed" and file_path(batch.storage_key).exists()


def test_bad_header_is_rejected_on_upload_and_nothing_stored():
    client, user = make_client("hdr@example.com")
    resp, batch = upload(client, user, "sip", data=b"Foo,Bar\n1,2\n")
    assert resp.status_code == 200 and batch is None


def test_bank_file_uploaded_as_sip_is_not_imported():
    client, user = make_client("wrongkind@example.com")
    resp, batch = upload(client, user, "sip", "bank_statement.csv")
    assert batch is None and Holding.objects.for_user(user).count() == 0


def test_other_users_batch_is_404_and_templates_download():
    a, ua = make_client("a@example.com")
    b, _ = make_client("b@example.com")
    _, batch = upload(a, ua, "sip", "sip_holdings.csv")
    assert b.get(reverse("imports:holdings_preview", args=[batch.pk])).status_code == 404
    assert confirm(b, batch, as_of_date=TODAY.isoformat()).status_code == 404
    r = a.get(reverse("imports:holdings_template", args=["stock"]))
    assert r.content == b"Symbol,Quantity,Buy Price,Current Price\r\n"
    assert a.get(reverse("imports:holdings_template", args=["bogus"])).status_code == 404


def test_old_bank_routes_redirect_for_holdings_batch():
    client, user = make_client("redir@example.com")
    _, batch = upload(client, user, "sip", "sip_holdings.csv")
    target = reverse("imports:holdings_preview", args=[batch.pk])
    assert client.get(reverse("imports:preview", args=[batch.pk])).url == target
    assert client.get(reverse("imports:mapping", args=[batch.pk])).url == target
    assert client.post(reverse("imports:bank_confirm", args=[batch.pk])).url == target
    assert Holding.objects.for_user(user).count() == 0
