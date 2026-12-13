"""T-119 salary verification. All figures are hand-calculated; take-home is 85000 (seed_user)."""

import csv
import io
import logging
import zipfile
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from apps.imports import bank_commit
from apps.imports.models import ImportBatch
from apps.ledger.models import Category, Transaction
from apps.privacy import deletion
from apps.privacy.models import AuditEvent
from apps.salary import services
from apps.salary.models import SalaryMatch
from tests.unit.privacy.helpers import seed_user

pytestmark = pytest.mark.django_db

ACME = "Acme Technologies Pvt Ltd"


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def employed(email="sal@example.com", employer=ACME):
    user = seed_user(email, with_staged_file=False)
    p = user.profile
    p.employer_name = employer
    p.save(update_fields=["employer_name"])
    return user


def credit(user, amount, note, day="2026-11-28"):
    return Transaction.objects.create(
        user=user,
        txn_date=day,
        amount=Decimal(amount),
        direction="in",
        type="income",
        note=note,
        source="import",
    )


def only_match(user):
    return SalaryMatch.objects.for_user(user).get()


def logged_in(user):
    c = Client()
    c.force_login(user)
    return c


def test_exact_match_is_verified():
    user = employed()
    t = credit(user, "85000", "NEFT-ACME TECHNOLOGIES PVT LTD-SALARY NOV")
    assert services.sync_matches(user) == 1
    m = only_match(user)
    assert (m.transaction_id, m.status, m.difference) == (t.pk, "verified", Decimal("0.00"))
    html = logged_in(user).get(reverse("dashboard:index") + "?month=2026-11").content.decode()
    assert "Salary credited" in html and "85,000.00" in html and "verified" in html


def test_difference_then_accept_and_reject():
    user = employed()
    credit(user, "82500", "NEFT ACME TECHNOLOGIES SALARY")  # 82500 - 85000 = -2500
    services.sync_matches(user)
    m = only_match(user)
    assert (m.status, m.difference) == ("differs", Decimal("-2500.00"))
    c = logged_in(user)
    html = c.get(reverse("dashboard:index") + "?month=2026-11").content.decode()
    assert "differs by" in html and "2,500.00" in html and "Accept" in html and "Reject" in html
    resp = c.post(reverse("salary:accept", args=[m.id]), {"back": "dashboard", "month": "2026-11"})
    assert resp.status_code == 302 and resp["Location"].endswith("/dashboard/?month=2026-11")
    m.refresh_from_db()
    assert m.status == "accepted"
    assert AuditEvent.objects.filter(action="salary_accept", object_id=str(m.id)).count() == 1
    c.post(reverse("salary:reject", args=[m.id]))
    m.refresh_from_db()
    assert m.status == "rejected"
    ev = AuditEvent.objects.get(action="salary_reject")
    assert (ev.object_type, ev.object_id, ev.user_id) == ("SalaryMatch", str(m.id), user.pk)
    # a re-run keeps the decision while the difference is unchanged
    services.sync_matches(user)
    m.refresh_from_db()
    assert m.status == "rejected"
    # B-8: a rejected credit shows as rejected on the card, not as "not found"
    html = c.get(reverse("dashboard:index") + "?month=2026-11").content.decode()
    assert "Salary credit from Acme Technologies Pvt Ltd rejected by you" in html
    assert "No salary credit found" not in html


def test_decision_resets_when_salary_changes():
    user = employed()
    credit(user, "82500", "ACME TECHNOLOGIES")
    services.sync_matches(user)
    m = only_match(user)
    services.decide(m, accept=False)
    p = user.profile
    p.monthly_take_home = Decimal("82500")  # now equal to the credit
    p.save(update_fields=["monthly_take_home"])
    services.sync_matches(user)
    m.refresh_from_db()
    assert (m.status, m.difference) == ("verified", Decimal("0.00"))


def test_no_employer_name_means_no_matches():
    user = employed(employer="")
    credit(user, "85000", "ACME TECHNOLOGIES SALARY")
    assert services.sync_matches(user) == 0
    assert SalaryMatch.objects.for_user(user).count() == 0
    html = logged_in(user).get(reverse("dashboard:index") + "?month=2026-11").content.decode()
    assert "Add your employer name" in html


def test_two_credits_in_a_month_exact_one_wins():
    user = employed()
    exact = credit(user, "85000", "ACME TECHNOLOGIES SALARY", "2026-11-28")
    credit(user, "20000", "ACME TECHNOLOGIES BONUS", "2026-11-30")
    services.sync_matches(user)
    m = only_match(user)  # the 20000 bonus (difference -65000) is not flagged
    assert (m.transaction_id, m.status) == (exact.pk, "verified")


def test_two_differing_credits_in_a_month_both_listed():
    user = employed()
    credit(user, "80000", "ACME TECHNOLOGIES", "2026-11-05")  # -5000
    credit(user, "90000", "ACME TECHNOLOGIES", "2026-11-25")  # +5000
    services.sync_matches(user)
    diffs = sorted(m.difference for m in SalaryMatch.objects.for_user(user))
    assert diffs == [Decimal("-5000.00"), Decimal("5000.00")]
    card = services.card_for_month(user, user.profile, 2026, 11)
    assert (card.state, card.amount, card.difference, card.higher) == (
        "differs",
        Decimal("80000"),
        Decimal("5000.00"),
        False,
    )


def test_another_companys_credit_is_not_matched():
    user = employed()
    credit(user, "85000", "NEFT BETA SOFTWARE PVT LTD SALARY")
    assert services.sync_matches(user) == 0
    html = logged_in(user).get(reverse("dashboard:index") + "?month=2026-11").content.decode()
    assert "No salary credit found from Acme Technologies Pvt Ltd this month" in html


def test_debits_and_manual_rows_are_not_matched():
    user = employed()
    Transaction.objects.create(
        user=user, txn_date="2026-11-28", amount=Decimal("85000"), direction="out",
        type="expense", note="ACME TECHNOLOGIES", source="import",
    )  # fmt: skip
    Transaction.objects.create(
        user=user, txn_date="2026-11-28", amount=Decimal("85000"), direction="in",
        type="income", note="ACME TECHNOLOGIES", source="manual",
    )  # fmt: skip
    assert services.sync_matches(user) == 0


def test_name_matching_ignores_case_spaces_punctuation_and_suffixes():
    user = employed(employer="Acme Technologies Pvt Ltd")
    credit(user, "85000", "IMPS/ACME-TECHNOLOGIES PRIVATE LIMITED/SAL")
    assert services.sync_matches(user) == 1
    assert services.normalise("ACME TECHNOLOGIES PRIVATE LIMITED") == "acmetechnologies"
    assert services.normalise("Acme Technologies Pvt. Ltd.") == "acmetechnologies"
    assert services.normalise("Acme Tech LLP") == "acmetech"
    assert services.normalise("Acme Tech Ltd") == services.normalise("ACME  TECH")


def test_runs_after_bank_import_commit_and_after_profile_edit():
    user = employed()
    Category.objects.create(user=user, name="Other", is_default=True, position=9)
    batch = ImportBatch.objects.create(
        user=user,
        kind="bank",
        source_format="csv",
        file_sha256="1" * 64,
        rows=[
            {"direction": "in", "date": "2026-11-28", "amount": "85000.00",
             "description": "NEFT ACME TECHNOLOGIES PRIVATE LIMITED"},
            {"direction": "out", "date": "2026-11-29", "amount": "500.00",
             "description": "SWIGGY"},
        ],
    )  # fmt: skip
    bank_commit.on_commit(batch)
    assert only_match(user).status == "verified"
    c = logged_in(user)
    resp = c.post(
        reverse("profiles:edit"),
        {"name": "Seed User", "age": "30", "salary": "80000", "ctc": "1320000",
         "employer_name": "ACME technologies"},
    )  # fmt: skip
    assert resp.status_code == 302
    m = only_match(user)
    assert (m.status, m.difference) == ("differs", Decimal("5000.00"))  # 85000 - 80000
    c.post(
        reverse("profiles:edit"),
        {"name": "Seed User", "age": "30", "salary": "80000", "ctc": "1320000",
         "employer_name": ""},
    )  # fmt: skip
    assert SalaryMatch.objects.for_user(user).count() == 0


def test_employer_name_too_long_is_refused():
    user = employed()
    resp = logged_in(user).post(
        reverse("profiles:edit"),
        {"name": "Seed User", "age": "30", "salary": "85000", "ctc": "1320000",
         "employer_name": "x" * 101},
    )  # fmt: skip
    assert resp.status_code == 400
    assert b"Employer name can be 100 characters at most" in resp.content


def test_isolation_and_404_for_another_users_match():
    a, b = employed("a@example.com"), employed("b@example.com")
    credit(a, "85000", "ACME TECHNOLOGIES")
    credit(b, "70000", "ACME TECHNOLOGIES")
    services.sync_matches(a)
    services.sync_matches(b)
    mb = only_match(b)
    ca = logged_in(a)
    assert ca.post(reverse("salary:accept", args=[mb.id])).status_code == 404
    assert ca.post(reverse("salary:reject", args=[mb.id])).status_code == 404
    mb.refresh_from_db()
    assert mb.status == "differs"
    assert not AuditEvent.objects.filter(action__startswith="salary_").exists()
    body = ca.get(reverse("salary:index")).content.decode()
    assert "70,000.00" not in body and "85,000.00" in body
    assert SalaryMatch.objects.for_user(a).count() == 1


def test_get_on_accept_is_not_allowed_and_anonymous_is_sent_to_sign_in():
    user = employed()
    credit(user, "70000", "ACME TECHNOLOGIES")
    services.sync_matches(user)
    m = only_match(user)
    assert logged_in(user).get(reverse("salary:accept", args=[m.id])).status_code == 405
    anon = Client().get(reverse("salary:index"))
    assert anon.status_code == 302 and "/accounts/login" in anon["Location"]


def test_delete_all_removes_matches():
    user = employed()
    credit(user, "85000", "ACME TECHNOLOGIES")
    services.sync_matches(user)
    assert SalaryMatch.objects.for_user(user).count() == 1
    assert "salary.SalaryMatch" in {t.label for t in deletion.targets()}
    deletion.delete_data(user)
    assert SalaryMatch.objects.for_user(user).count() == 0


def test_export_includes_matches_and_employer():
    user = employed()
    credit(user, "82500", "ACME TECHNOLOGIES")
    services.sync_matches(user)
    resp = logged_in(user).post(reverse("privacy:export"))
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    rows = list(csv.reader(io.StringIO(zf.read("salary_matches.csv").decode())))
    assert rows[0] == ["date", "credited", "status", "difference"]
    assert rows[1:] == [["28/11/2026", "82500.00", "differs", "-2500.00"]]
    prof = list(csv.reader(io.StringIO(zf.read("profile.csv").decode())))
    assert prof[0][-1] == "employer_name" and prof[1][-1] == ACME


def test_no_amounts_in_logs(caplog):
    user = employed()
    credit(user, "82500", "ACME TECHNOLOGIES")
    with caplog.at_level(logging.DEBUG):
        services.sync_matches(user)
        m = only_match(user)
        logged_in(user).post(reverse("salary:accept", args=[m.id]))
        logged_in(user).get(reverse("salary:index"))
    text = caplog.text
    assert "82500" not in text and "2500" not in text and "85000" not in text
    assert str(m) == f"salarymatch#{m.pk}"


def test_step1_saves_employer_name(settings):
    from django.contrib.auth import get_user_model

    from apps.profiles.models import record_consent
    from tests.unit.conftest_onboarding import pdf_bytes

    user = get_user_model().objects.create_user("s1@example.com", "correct horse battery staple")
    record_consent(user)
    from django.core.files.uploadedfile import SimpleUploadedFile

    resp = logged_in(user).post(
        reverse("profiles:step1"),
        {"name": "New User", "age": "28", "salary": "50000", "ctc": "700000",
         "employer_name": "  Globex   Corp ",
         "slip": SimpleUploadedFile("s.pdf", pdf_bytes(), content_type="application/pdf")},
    )  # fmt: skip
    assert resp.status_code == 302
    assert user.profile.employer_name == "Globex Corp"
