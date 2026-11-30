"""T-022: age and INR validators, including Indian digit grouping and the CTC warning."""

from decimal import Decimal

import pytest

from apps.core.templatetags.inr import format_inr
from apps.profiles.validators import (
    ctc_below_twelve_months,
    is_under_18,
    parse_age,
    parse_inr,
)


@pytest.mark.parametrize("raw", ["18", "28", "100", " 45 "])
def test_valid_ages(raw):
    age, err = parse_age(raw)
    assert err is None and age == int(raw)


@pytest.mark.parametrize(
    ("raw", "msg"),
    [
        ("", "Enter your age."),
        ("abc", "Age must be a whole number, like 28."),
        ("28.5", "Age must be a whole number, like 28."),
        ("-3", "Age must be a whole number, like 28."),
        ("٢٨", "Age must be a whole number, like 28."),  # non-ASCII digits refused
        ("17", "You must be 18 or older."),
        ("101", "Age can be 100 at most."),
    ],
)
def test_invalid_ages(raw, msg):
    assert parse_age(raw)[1] == msg


def test_under_18_detection():
    assert is_under_18("17") and is_under_18("0") and is_under_18(" 5 ")
    assert not is_under_18("18") and not is_under_18("") and not is_under_18("abc")
    assert not is_under_18("17.5")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("85000", Decimal("85000.00")),
        ("85,000", Decimal("85000.00")),
        ("13,20,000", Decimal("1320000.00")),  # Indian grouping: the prototype comma bug
        ("₹ 13,20,000", Decimal("1320000.00")),
        ("85000.5", Decimal("85000.50")),
        ("0.01", Decimal("0.01")),
        ("999,999,999,999.99", Decimal("999999999999.99")),
    ],
)
def test_valid_money_is_decimal(raw, expected):
    value, err = parse_inr(raw, "monthly salary")
    assert err is None and value == expected and isinstance(value, Decimal)


@pytest.mark.parametrize(
    ("raw", "msg"),
    [
        ("", "Enter your monthly salary."),
        ("   ", "Enter your monthly salary."),
        ("abc", "Monthly salary must be a number, like 85000."),
        ("1e5", "Monthly salary must be a number, like 85000."),
        ("nan", "Monthly salary must be a number, like 85000."),
        ("inf", "Monthly salary must be a number, like 85000."),
        ("0", "Monthly salary must be more than zero."),
        ("0.00", "Monthly salary must be more than zero."),
        ("-5", "Monthly salary must be more than zero."),
        ("100.123", "Monthly salary can have at most 2 decimal places."),
        ("1000000000000", "Monthly salary is too large."),
    ],
)
def test_invalid_money(raw, msg):
    value, err = parse_inr(raw, "monthly salary")
    assert value is None and err == msg


def test_ctc_warning_uses_comma_stripped_values():
    salary, _ = parse_inr("85,000", "monthly salary")
    low, _ = parse_inr("9,00,000", "annual CTC")  # 12 x 85,000 = 10,20,000 > 9,00,000
    ok, _ = parse_inr("13,20,000", "annual CTC")
    exact, _ = parse_inr("10,20,000", "annual CTC")
    assert ctc_below_twelve_months(salary, low) is True
    assert ctc_below_twelve_months(salary, ok) is False
    assert ctc_below_twelve_months(salary, exact) is False  # equal is not "below"
    assert ctc_below_twelve_months(None, ok) is False


def test_inr_filter_indian_grouping():
    assert format_inr(Decimal("1320000")) == "₹13,20,000"
    assert format_inr(Decimal("85000")) == "₹85,000"
    assert format_inr(Decimal("999")) == "₹999"
    assert format_inr(Decimal("10000000")) == "₹1,00,00,000"
    assert format_inr(Decimal("1020000.50")) == "₹10,20,000.50"
