"""T-116 Sprint 4 seam. The 501 stubs are gone (superseded by the real pages, see decisions.md);
what stays is the access rule: every Sprint 4 route needs a login and bank_confirm is POST only."""

import uuid

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.profiles.models import record_consent

pytestmark = pytest.mark.django_db
BID = uuid.uuid4()
ROUTES = [
    ("imports:template", {}),
    ("imports:template_download", {}),
    ("imports:pdf", {}),
    ("imports:mapping", {"batch_id": BID}),
    ("imports:preview", {"batch_id": BID}),
]


@pytest.fixture
def client():
    user = get_user_model().objects.create_user("seam@example.com", "correct horse battery staple")
    record_consent(user)
    c = Client()
    c.force_login(user)
    return c


@pytest.mark.parametrize(("name", "kwargs"), ROUTES)
def test_routes_require_login(name, kwargs):
    assert Client().get(reverse(name, kwargs=kwargs)).status_code in (302, 401, 403)


@pytest.mark.parametrize(("name", "kwargs"), ROUTES[:3])
def test_static_pages_are_real_not_stubs(client, name, kwargs):
    assert client.get(reverse(name, kwargs=kwargs)).status_code == 200


def test_bank_confirm_is_post_only_login_only_and_404_for_unknown_batch(client):
    url = reverse("imports:bank_confirm", kwargs={"batch_id": BID})
    assert client.get(url).status_code == 405
    assert client.post(url).status_code == 404
    assert Client().post(url).status_code == 302
