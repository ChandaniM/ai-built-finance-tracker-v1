"""T-115 seam: ledger and imports apps are wired; limits and log hook exist."""

import logging

from django.apps import apps
from django.conf import settings
from django.urls import resolve, reverse


def test_apps_installed():
    assert apps.is_installed("apps.ledger")
    assert apps.is_installed("apps.imports")


def test_url_names_resolve_to_the_new_apps():
    assert reverse("ledger:index") == "/expenses/"
    assert reverse("imports:index") == "/imports/"
    assert resolve("/expenses/").app_name == "ledger"
    assert resolve("/imports/").app_name == "imports"


def test_imports_limits_block():
    assert settings.IMPORTS == {"MAX_FILE_BYTES": 10 * 1024 * 1024, "MAX_ROWS": 20_000}


def test_logging_hook_point_exists_and_is_a_placeholder_passthrough():
    assert "redact_sensitive" in settings.LOGGING["filters"]
    assert "redact_sensitive" in settings.LOGGING["handlers"]["console"]["filters"]
    from apps.core.logfilters import RedactSensitiveFilter

    record = logging.LogRecord("t", logging.INFO, "f", 1, "msg", None, None)
    assert RedactSensitiveFilter().filter(record) is True
