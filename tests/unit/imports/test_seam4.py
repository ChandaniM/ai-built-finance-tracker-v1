"""T-116 Sprint 4 seam: stub routes exist, answer 501 and need consent; hooks are inert."""

import uuid

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
BID = uuid.uuid4()
GET_ROUTES = [
    ("imports:mapping", {"batch_id": BID}),
    ("imports:preview", {"batch_id": BID}),
    ("imports:template", {}),
    ("imports:template_download", {}),
    ("imports:pdf", {}),
]


@pytest.fixture
def client():
    user = get_user_model().objects.create_user("seam@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    return c


@pytest.mark.parametrize(("name", "kwargs"), GET_ROUTES)
def test_stub_get_routes_return_501(client, name, kwargs):
    assert client.get(reverse(name, kwargs=kwargs)).status_code == 501


def test_bank_confirm_stub_is_post_only_501(client):
    url = reverse("imports:bank_confirm", kwargs={"batch_id": BID})
    assert client.get(url).status_code == 405
    assert client.post(url).status_code == 501


@pytest.mark.parametrize(("name", "kwargs"), GET_ROUTES)
def test_stub_routes_require_login(name, kwargs):
    assert Client().get(reverse(name, kwargs=kwargs)).status_code in (302, 401, 403)
