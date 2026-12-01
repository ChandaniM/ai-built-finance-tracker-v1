"""T-031: amounts, notes, account numbers and file contents never reach a log."""

import io
import logging

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.core.logfilters import RedactSensitiveFilter
from apps.profiles.models import record_consent
from tests.unit.ledger.test_expense_views import add_via_ui, csrf, post_data

User = get_user_model()
scrub = RedactSensitiveFilter.scrub


@pytest.fixture
def captured():
    """Real handler on the root logger with the filter the settings put on the console handler."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    handler.addFilter(RedactSensitiveFilter())
    root = logging.getLogger()
    old_level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    yield stream
    root.removeHandler(handler)
    root.setLevel(old_level)


def emit(captured, msg, *args, **kw):
    logging.getLogger("t031").warning(msg, *args, **kw)
    return captured.getvalue()


@pytest.mark.parametrize(
    "text",
    [
        "paid ₹4,56,789.50 today",
        "paid Rs. 4,56,789 today",
        "INR 456789",
        "amount=456789.50",
        'amount: "456789"',
        "{'amount': '456789.50'}",
        "note=Birthday gift for Meera",
        "narration: 'UPI/Meera/gift'",
        "account 123456789012 debited",
        "acct no 1234 5678 9012",
        "account_number=123456789012",
        "content=%PDF-1.4 secretbody",
        "payload b'Date,Narration\\n01/11,Rent'",
    ],
)
def test_scrub_hides_sensitive_values(text):
    out = scrub(text)
    for secret in (
        "456789",
        "Birthday",
        "Meera",
        "123456789012",
        "5678 9012",
        "secretbody",
        "Rent",
    ):
        assert secret not in out, (text, out)
    assert "***" in out


def test_scrub_leaves_ordinary_text_alone():
    msg = "GET /expenses/ 200 in 12 ms, 3 rows"
    assert scrub(msg) == msg


def test_filter_redacts_lazy_args(captured):
    out = emit(captured, "saved %s for %s", "amount=250.00", "note=Auto")
    assert "250.00" not in out
    assert "Auto" not in out
    assert "saved" in out


def test_filter_redacts_traceback_text(captured):
    try:
        raise ValueError("bad amount=987654.32 in note=PrivateNote")
    except ValueError:
        logging.getLogger("t031").exception("failed")
    out = captured.getvalue()
    assert "failed" in out
    assert "Traceback" in out
    assert "987654.32" not in out
    assert "PrivateNote" not in out


def test_filter_never_drops_a_record():
    rec = logging.LogRecord("x", logging.INFO, __file__, 1, "amount=1", None, None)
    assert RedactSensitiveFilter().filter(rec) is True


def test_settings_attach_the_filter_to_the_console_handler():
    assert "redact_sensitive" in settings.LOGGING["handlers"]["console"]["filters"]
    cfg = settings.LOGGING["filters"]["redact_sensitive"]["()"]
    assert cfg.endswith("RedactSensitiveFilter")


@pytest.mark.django_db
def test_expense_flow_leaves_no_amount_or_note_in_logs(captured):
    """Add (good and bad), edit, delete through the real views, logging everything at DEBUG."""
    user = User.objects.create_user("asha@example.com", "correct horse battery staple")
    record_consent(user)
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    marker_note = "ZXQ-private-note-77"
    add_via_ui(client, user, amount="4,56,789.25", note=marker_note)  # valid
    add_via_ui(client, user, amount="-98765.4", note=marker_note + "bad")  # invalid
    from apps.ledger.models import Transaction

    exp = Transaction.objects.for_user(user).get()
    edit = reverse("ledger:edit", args=[exp.pk])
    data = post_data(user, amount="3,21,654.75", note=marker_note + "edited")
    data["csrfmiddlewaretoken"] = csrf(client, edit)
    client.post(edit, data)
    delete = reverse("ledger:delete", args=[exp.pk])
    client.post(delete, {"csrfmiddlewaretoken": csrf(client, delete)})
    logs = captured.getvalue()
    for secret in ("456789", "98765", "321654", marker_note, "4,56,789"):
        assert secret not in logs
