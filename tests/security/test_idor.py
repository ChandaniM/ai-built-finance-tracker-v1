"""T-060 / arch s.6: user B must get 404 for user A's objects on every route that takes an id.

The route list comes from the URLconf (tests/security/routes.py), so new routes are covered
without editing this file. Control requests as user A prove the URLs are real, so a 404 for B
means "not yours" and not "bad URL".
"""

import pytest
from django.urls import reverse

from apps.documents.models import Document
from apps.documents.services import slip_path
from apps.imports.models import ImportBatch
from apps.investments.models import Holding
from apps.ledger.models import Transaction
from tests.security.conftest import signed_in
from tests.security.routes import (
    NEUTRAL_PARAMS,
    OWNED_PARAMS,
    all_routes,
    fill,
    owned_routes,
    params_of,
    unclassified,
)

pytestmark = pytest.mark.django_db


def _variants(route: str, a_objects: dict) -> list[str]:
    """Concrete URLs for `route` pointing at A's objects (one per batch for batch routes)."""
    base = {
        **NEUTRAL_PARAMS,
        **{k: a_objects[k] for k in ("pk", "doc_id", "user_id", "match_id", "holding_id")},
    }
    if "batch_id" in params_of(route):
        return [fill(route, {**base, "batch_id": b}) for b in a_objects["batch_ids"]]
    return [fill(route, base)]


def test_every_url_parameter_is_classified():
    """A new route with an unknown parameter must be classified here before it ships."""
    unknown = {r: unclassified(r) for r in all_routes() if unclassified(r)}
    assert unknown == {}, f"classify these parameters in tests/security/routes.py: {unknown}"


def test_route_inventory_covers_the_known_object_routes():
    owned = owned_routes()
    for expected in ("expenses/<str:pk>/edit/", "documents/<uuid:doc_id>/"):
        assert expected in owned
    assert sum("<uuid:batch_id>" in r for r in owned) >= 7  # mapping, preview, tags, holdings...
    assert "account/slip/<uuid:doc_id>/delete/" in owned


def test_user_b_gets_404_for_user_a_objects_on_every_route(user_a, user_b, a_objects):
    client = signed_in(user_b)
    checked = 0
    for route in owned_routes():
        for url in _variants(route, a_objects):
            get, post = client.get(url), client.post(url, {"confirm": "DELETE"})
            statuses = (get.status_code, post.status_code)
            assert set(statuses) <= {404, 405} and 404 in statuses, (url, statuses)
            checked += 1
    assert checked >= 12


def test_user_a_can_reach_own_objects_so_the_404s_above_mean_not_yours(user_a, a_objects):
    """Control: for every id parameter some route answers A with a real page, never a 5xx."""
    client = signed_in(user_a)
    reached: dict[str, bool] = {p: False for p in OWNED_PARAMS - {"user_id"}}
    for route in owned_routes():
        for url in _variants(route, a_objects):
            status = client.get(url).status_code
            assert status < 500, (url, status)
            for param in params_of(route):
                if param in reached and status != 404:
                    reached[param] = True
    assert all(reached.values()), reached


def test_failed_attempts_by_b_changed_nothing_of_a(user_a, user_b, a_objects, media):
    client = signed_in(user_b)
    doc = Document.objects.for_user(user_a).get()
    before = (
        Transaction.objects.for_user(user_a).count(),
        list(ImportBatch.objects.for_user(user_a).values_list("pk", "status")),
        Holding.objects.for_user(user_a).count(),
    )
    for route in owned_routes():
        for url in _variants(route, a_objects):
            client.post(url, {"confirm": "DELETE", "acknowledge": "on"})
    after = (
        Transaction.objects.for_user(user_a).count(),
        list(ImportBatch.objects.for_user(user_a).values_list("pk", "status")),
        Holding.objects.for_user(user_a).count(),
    )
    assert after == before
    assert Document.objects.for_user(user_a).filter(pk=doc.pk).exists()
    assert slip_path(doc.storage_key).is_file()


def test_bs_account_actions_never_touch_a(user_a, user_b):
    """Account and privacy actions take no id: they act on the signed-in user only."""
    client = signed_in(user_b)
    assert client.post(reverse("privacy:delete_all"), {"confirm": "DELETE"}).status_code == 302
    assert Transaction.objects.for_user(user_a).count() == 3
    assert Document.objects.for_user(user_a).exists()
    assert Holding.objects.for_user(user_a).exists()
    assert ImportBatch.objects.for_user(user_a).count() == 2


def test_bs_pages_do_not_leak_as_data(user_a, user_b, a_objects):
    client = signed_in(user_b)
    secrets = [a_objects["doc_id"], a_objects["pk"], *a_objects["batch_ids"], "ACME", "victim-a"]
    for name in ("ledger:index", "imports:index", "privacy:account", "dashboard:index"):
        body = client.get(reverse(name)).content.decode()
        for needle in secrets:
            assert needle not in body, (name, needle)


def test_unsigned_visitor_gets_no_object_page(user_a, a_objects):
    from django.test import Client

    anon = Client()
    for route in owned_routes():
        for url in _variants(route, a_objects):
            r = anon.get(url)
            assert r.status_code in (302, 404, 405), (url, r.status_code)
            if r.status_code == 302:
                assert "/accounts/login/" in r.url, url
