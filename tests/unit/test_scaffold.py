from django.conf import settings
from django.test import Client


def test_django_version_is_5_2_lts():
    import django

    assert django.VERSION[:2] == (5, 2)


def test_dev_settings_loaded():
    assert settings.SETTINGS_MODULE == "config.settings.dev"
    assert settings.USE_TZ is True


def test_unknown_url_returns_404():
    assert Client().get("/does-not-exist/").status_code == 404
