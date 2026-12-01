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


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("A/C 1234 5678 9012 X", "A/C XXXXXXXX9012 X"),
        ("A/C 5010-0123-4567", "A/C XXXXXXXX4567"),
        ("TO 123456789 NEFT", "TO XXXXX6789 NEFT"),  # 9 digits: shortest account number
        ("TO 123456789012345678 X", "TO XXXXXXXXXXXXXX5678 X"),  # 18 digits
    ],
)
def test_account_numbers_of_9_to_18_digits_are_masked_even_when_grouped(raw, expected):
    assert mask_account_numbers(raw) == expected


@pytest.mark.parametrize(
    "text",
    [
        "CHQ 123456 CLEARED",  # 6 digits: cheque number
        "REF 12345678",  # 8 digits: not an account number (documented decision)
        "ON 01-10-2026 5000",  # date then amount: groups of 1-2 digits never join
        "ON 01 10 2026",
        "PAID 1234 5678",  # 8 digits in groups
    ],
)
def test_5_to_8_digit_runs_and_dates_are_left_alone(text):
    assert mask_account_numbers(text) == text


def test_none_is_empty():
    assert mask_account_numbers(None) == ""
