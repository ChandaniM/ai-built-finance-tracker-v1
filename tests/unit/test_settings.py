import importlib
import sys

import pytest
from django.core.exceptions import ImproperlyConfigured

ENV_MODULES = ["config.settings.staging", "config.settings.prod"]


DB_VARS = ["DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT"]


def _set_db_env(monkeypatch):
    for name in DB_VARS:
        monkeypatch.setenv(name, "dummy")


def _fresh_import(name: str):
    for mod in [m for m in sys.modules if m.startswith("config.settings")]:
        del sys.modules[mod]
    return importlib.import_module(name)


@pytest.mark.parametrize("module", ENV_MODULES)
def test_missing_secret_key_fails(monkeypatch, module):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("ALLOWED_HOSTS", "example.test")
    with pytest.raises(ImproperlyConfigured, match="SECRET_KEY"):
        _fresh_import(module)


@pytest.mark.parametrize("module", ENV_MODULES)
def test_empty_secret_key_fails(monkeypatch, module):
    monkeypatch.setenv("SECRET_KEY", "")
    monkeypatch.setenv("ALLOWED_HOSTS", "example.test")
    with pytest.raises(ImproperlyConfigured, match="SECRET_KEY"):
        _fresh_import(module)


def test_prod_loads_with_env_and_is_hardened(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-value-not-real")
    monkeypatch.setenv("ALLOWED_HOSTS", "a.test,b.test")
    _set_db_env(monkeypatch)
    prod = _fresh_import("config.settings.prod")
    assert prod.SECRET_KEY == "test-value-not-real"  # noqa: S105
    assert prod.ALLOWED_HOSTS == ["a.test", "b.test"]
    assert prod.DEBUG is False
    assert prod.SESSION_COOKIE_SECURE is True


def test_no_secret_literals_in_prod_settings():
    from pathlib import Path

    from django.conf import settings

    prod = Path(settings.BASE_DIR) / "config" / "settings" / "prod.py"
    assert 'SECRET_KEY = "' not in prod.read_text()


@pytest.mark.parametrize("module", ENV_MODULES)
@pytest.mark.parametrize("missing", DB_VARS)
def test_missing_db_variable_fails(monkeypatch, module, missing):
    monkeypatch.setenv("SECRET_KEY", "dummy")
    monkeypatch.setenv("ALLOWED_HOSTS", "example.test")
    _set_db_env(monkeypatch)
    monkeypatch.delenv(missing)
    with pytest.raises(ImproperlyConfigured, match=missing):
        _fresh_import(module)
