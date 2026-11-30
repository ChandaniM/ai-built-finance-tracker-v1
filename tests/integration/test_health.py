import pytest
from django.db import connection


@pytest.mark.django_db
def test_health_ok(client):
    response = client.get("/healthz/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}


def test_health_reports_db_down(client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(connection, "cursor", boom)
    assert client.get("/healthz/").status_code == 503


def test_home_placeholder(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Finance Tracker" in response.content
