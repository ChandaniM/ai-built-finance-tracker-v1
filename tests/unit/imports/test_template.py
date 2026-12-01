"""T-037 generic CSV template page and download."""

import io

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.imports import template_view
from apps.imports.parser import parse_statement
from apps.imports.safety import check_upload
from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    user = get_user_model().objects.create_user("tpl@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    return c


def test_pages_need_login():
    for name in ("imports:template", "imports:template_download"):
        r = Client().get(reverse(name))
        assert r.status_code == 302 and "/accounts/login/" in r.url


def test_page_documents_every_column_and_offers_download(client):
    html = client.get(reverse("imports:template")).content.decode()
    for col in template_view.HEADERS:
        assert f">{col}<" in html
    assert reverse("imports:template_download") in html
    assert "dd/mm/yyyy" in html and "refunds and bank interest" in html


def test_download_is_a_csv_attachment_with_headers_only(client):
    r = client.get(reverse("imports:template_download"))
    assert r.status_code == 200
    assert r["Content-Type"].startswith("text/csv")
    assert "attachment" in r["Content-Disposition"] and ".csv" in r["Content-Disposition"]
    assert r.content.decode().strip() == "Date,Description,Debit,Credit"


def test_template_is_accepted_by_our_own_parser(client):
    """Template headers map automatically; no row, so nothing could be imported by accident."""

    class Up(io.BytesIO):
        name = "template.csv"
        size = 0
        content_type = "text/csv"

    raw = client.get(reverse("imports:template_download")).content
    up = Up(raw)
    up.size = len(raw)
    checked = check_upload(up)
    result = parse_statement(checked)
    assert result.rows == [] and result.column_mapping
    assert not [e for e in result.errors if "Required column" in e.reason]


def test_post_not_allowed(client):
    assert client.post(reverse("imports:template")).status_code == 405
