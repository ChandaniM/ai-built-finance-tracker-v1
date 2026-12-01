"""T-041 account number masking: last 4 digits only."""

import pytest

from apps.imports.masking import mask_account, mask_account_numbers


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("123456789012", "XXXXXXXX9012"),
        ("1234", "XXXX"),
        ("12", "XX"),
        ("12345", "X2345"),
        ("", ""),
        (None, ""),
        ("AC 5010-0123-4567", "XXXXXXXX4567"),
    ],
)
def test_mask_account(raw, expected):
    assert mask_account(raw) == expected


def test_mask_in_text_keeps_last_four_only():
    out = mask_account_numbers("NEFT TO A/C 123456789012 RENT")
    assert out == "NEFT TO A/C XXXXXXXX9012 RENT"
    assert "12345678" not in out


@pytest.mark.parametrize(
    "text",
    [
        "GROCERY MADEUP MART",
        "BILL 1,45,075.00",
        "REFUND 12345678.50",
        "ON 01102026",  # 8 digits: a date, not an account
        "already XXXXXX1234",
        "",
    ],
)
def test_non_account_text_is_untouched(text):
    assert mask_account_numbers(text) == text


def test_none_is_empty():
    assert mask_account_numbers(None) == ""
