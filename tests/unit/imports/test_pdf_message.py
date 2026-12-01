"""T-038 PDF statement message."""

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from apps.imports import views_pdf
from apps.imports.models import ImportBatch
from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    user = get_user_model().objects.create_user("pdf@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    return c


def test_ready_flag_is_on():
    assert views_pdf.READY is True


def test_page_needs_login():
    assert Client().get(reverse("imports:pdf")).status_code == 302


def test_page_has_friendly_message_and_template_offer(client):
    html = client.get(reverse("imports:pdf")).content.decode()
    assert "PDF statements are not supported yet" in html
    assert reverse("imports:template_download") in html
    assert reverse("imports:index") in html


def test_uploading_a_pdf_lands_on_the_message_and_stores_nothing(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"
    pdf = SimpleUploadedFile("statement.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n")
    r = client.post(reverse("imports:index"), {"statement": pdf})
    assert r.status_code == 302 and r.url == reverse("imports:pdf")
    assert not (tmp_path / "media" / "imports").exists()
    assert ImportBatch.objects.unscoped().count() == 0
