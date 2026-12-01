"""T-030: expense UI (list, add, edit, delete with confirmation, accessible forms, isolation)."""

import re
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.ledger import services as svc
from apps.ledger.models import Transaction
from apps.profiles.models import record_consent

User = get_user_model()
pytestmark = pytest.mark.django_db
PW = "correct horse battery staple"
INDEX = reverse("ledger:index")


def make_user(email):
    u = User.objects.create_user(email, PW)
    record_consent(u)
    return u


def make_client(user):
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    return c


@pytest.fixture
def asha():
    return make_user("asha@example.com")


@pytest.fixture
def ravi():
    return make_user("ravi@example.com")


@pytest.fixture
def client(asha):
    return make_client(asha)


def csrf(client, url=INDEX):
    resp = client.get(url)
    return re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', resp.content.decode()).group(1)


def post_data(user, **over):
    cat = svc.ensure_default_categories(user)[0]
    data = {"date": "27/11/2026", "amount": "250", "category": str(cat.pk), "note": "Auto"}
    data.update(over)
    return data


def add_via_ui(client, user, **over):
    data = post_data(user, **over)
    data["csrfmiddlewaretoken"] = csrf(client)
    return client.post(INDEX, data)


def only_expense(user):
    return Transaction.objects.for_user(user).get()


def test_anonymous_redirected_to_login():
    resp = Client().get(INDEX)
    assert resp.status_code == 302
    assert "/accounts/login" in resp["Location"]


def test_empty_month_says_so(client):
    resp = client.get(INDEX)
    assert resp.status_code == 200
    assert "No expenses in" in resp.content.decode()
    assert "Add an expense" in resp.content.decode()


def test_add_250_then_listed(client, asha):
    resp = add_via_ui(client, asha)
    assert resp.status_code == 302
    assert resp["Location"] == f"{INDEX}?month=2026-11"
    assert only_expense(asha).amount == Decimal("250.00")
    page = client.get(resp["Location"], follow=True).content.decode()
    assert "₹250" in page
    assert "27/11/2026" in page
    assert "Expense added." in page


def test_list_uses_indian_grouping(client, asha):
    add_via_ui(client, asha, amount="1,25,000.50", date="03/11/2026")
    page = client.get(f"{INDEX}?month=2026-11").content.decode()
    assert "₹1,25,000.50" in page
    assert "125000" not in page


def test_month_total_shown(client, asha):
    add_via_ui(client, asha, amount="4,800", date="03/11/2026")
    add_via_ui(client, asha, amount="640", date="27/11/2026")
    page = client.get(f"{INDEX}?month=2026-11").content.decode()
    assert "₹5,440" in page


def test_invalid_amount_shows_error_tied_by_aria(client, asha):
    resp = add_via_ui(client, asha, amount="-5")
    html = resp.content.decode()
    assert resp.status_code == 400
    assert "Amount must be a number above zero." in html
    assert re.search(
        r'id="amount"[^>]*aria-invalid="true"[^>]*aria-describedby="amount-h amount-e"', html
    )
    assert 'id="amount-e"' in html
    assert 'role="alert"' in html
    assert 'value="-5"' in html  # typed text is kept
    assert Transaction.objects.for_user(asha).count() == 0


def test_invalid_date_and_category(client, asha):
    resp = add_via_ui(client, asha, date="2026-11-27", category="nope")
    html = resp.content.decode()
    assert resp.status_code == 400
    assert 'aria-describedby="date-h date-e"' in html
    assert 'aria-describedby="category-e"' in html


def test_edit_form_prefilled_and_saves(client, asha):
    add_via_ui(client, asha)
    exp = only_expense(asha)
    url = reverse("ledger:edit", args=[exp.pk])
    html = client.get(url).content.decode()
    assert 'value="27/11/2026"' in html
    assert 'value="250.00"' in html
    data = post_data(asha, amount="1,899", note="Shoes", date="19/11/2026")
    data["csrfmiddlewaretoken"] = csrf(client, url)
    resp = client.post(url, data)
    assert resp.status_code == 302
    exp.refresh_from_db()
    assert exp.amount == Decimal("1899.00")
    assert exp.note == "Shoes"
    assert exp.txn_date == date(2026, 11, 19)


def test_edit_validation_error(client, asha):
    add_via_ui(client, asha)
    exp = only_expense(asha)
    url = reverse("ledger:edit", args=[exp.pk])
    data = post_data(asha, amount="0")
    data["csrfmiddlewaretoken"] = csrf(client, url)
    resp = client.post(url, data)
    assert resp.status_code == 400
    assert "Amount must be a number above zero." in resp.content.decode()
    exp.refresh_from_db()
    assert exp.amount == Decimal("250.00")


def test_delete_asks_for_confirmation_and_get_does_not_delete(client, asha):
    add_via_ui(client, asha)
    exp = only_expense(asha)
    url = reverse("ledger:delete", args=[exp.pk])
    resp = client.get(url)
    assert resp.status_code == 200
    assert "Delete this expense?" in resp.content.decode()
    assert "Yes, delete expense" in resp.content.decode()
    assert Transaction.objects.for_user(asha).count() == 1


def test_delete_post_removes_and_list_is_empty(client, asha):
    add_via_ui(client, asha)
    exp = only_expense(asha)
    url = reverse("ledger:delete", args=[exp.pk])
    resp = client.post(url, {"csrfmiddlewaretoken": csrf(client, url)})
    assert resp.status_code == 302
    assert Transaction.objects.for_user(asha).count() == 0
    page = client.get(resp["Location"]).content.decode()
    assert "No expenses in" in page


def test_post_without_csrf_is_refused(client, asha):
    resp = client.post(INDEX, post_data(asha))
    assert resp.status_code == 403
    assert Transaction.objects.for_user(asha).count() == 0


def test_user_b_gets_404_on_user_a_expense(client, asha, ravi):
    add_via_ui(client, asha)
    exp = only_expense(asha)
    b = make_client(ravi)
    edit_url = reverse("ledger:edit", args=[exp.pk])
    del_url = reverse("ledger:delete", args=[exp.pk])
    assert b.get(edit_url).status_code == 404
    assert b.get(del_url).status_code == 404
    token = csrf(b)
    data = post_data(ravi) | {"csrfmiddlewaretoken": token}
    assert b.post(edit_url, data).status_code == 404
    assert b.post(del_url, {"csrfmiddlewaretoken": token}).status_code == 404
    exp.refresh_from_db()
    assert exp.amount == Decimal("250.00")


def test_user_b_does_not_see_user_a_rows(client, asha, ravi):
    add_via_ui(client, asha, note="AshaSecretNote")
    page = make_client(ravi).get(f"{INDEX}?month=2026-11").content.decode()
    assert "AshaSecretNote" not in page
    assert "₹250" not in page


def test_user_b_cannot_use_user_a_category(client, asha, ravi):
    a_cat = svc.ensure_default_categories(asha)[0]
    b = make_client(ravi)
    svc.ensure_default_categories(ravi)
    data = post_data(ravi, category=str(a_cat.pk)) | {"csrfmiddlewaretoken": csrf(b)}
    assert b.post(INDEX, data).status_code == 400
    assert Transaction.objects.for_user(ravi).count() == 0


def test_bad_or_future_month_falls_back_to_current(client):
    today = timezone.localdate()
    current = today.strftime("%B %Y")
    assert current in client.get(f"{INDEX}?month=garbage").content.decode()
    assert current in client.get(f"{INDEX}?month=2999-01").content.decode()


def test_nav_expenses_link_points_to_real_page(client):
    html = client.get(INDEX).content.decode()
    assert 'aria-current="page"' in html
    assert "arrives in a later update" not in html
