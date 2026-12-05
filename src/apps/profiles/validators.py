"""Step 1 field validators (T-022, FR-2, FR-3). Pure functions, no database.

Messages follow the approved prototype (docs/03-design/prototype/app.js validate1).
Money is Decimal. Indian digit grouping ("13,20,000"), a rupee sign and spaces are stripped
BEFORE parsing and before the CTC comparison (the prototype's comma bug, design-review item 9).
"""

from __future__ import annotations

import re
from decimal import Decimal

MIN_AGE = 18
MAX_AGE = 100
MAX_NAME = 100
MAX_MONEY = Decimal("999999999999.99")  # numeric(14,2) holds up to 12 integer digits

_ASCII_INT = re.compile(r"^[0-9]+$")
_NUMBER = re.compile(r"^-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")


def clean_name(raw: str | None) -> tuple[str, str | None]:
    name = " ".join((raw or "").split())
    if not name:
        return "", "Enter your full name."
    if len(name) > MAX_NAME:
        return name, f"Name can be {MAX_NAME} characters at most."
    return name, None


def clean_employer(raw: str | None) -> tuple[str, str | None]:
    """Optional employer name (T-119): blank is fine; spaces collapsed; at most MAX_NAME."""
    name = " ".join((raw or "").split())
    if len(name) > MAX_NAME:
        return name, f"Employer name can be {MAX_NAME} characters at most."
    return name, None


def parse_age(raw: str | None) -> tuple[int | None, str | None]:
    """Returns (age, error). Under 18 is reported as an error here; the view turns it into the
    refusal screen (use `is_under_18`)."""
    text = (raw or "").strip()
    if not text:
        return None, "Enter your age."
    if not _ASCII_INT.match(text):
        return None, "Age must be a whole number, like 28."
    age = int(text)
    if age < MIN_AGE:
        return age, "You must be 18 or older."
    if age > MAX_AGE:
        return age, f"Age can be {MAX_AGE} at most."
    return age, None


def is_under_18(raw: str | None) -> bool:
    text = (raw or "").strip()
    return bool(_ASCII_INT.match(text)) and int(text) < MIN_AGE


def strip_money_text(raw: str | None) -> str:
    return re.sub(r"[,\s₹]", "", raw or "").replace("INR", "").replace("Rs.", "")


def parse_inr(raw: str | None, label: str) -> tuple[Decimal | None, str | None]:
    """Parse a rupee amount. `label` is lower-case, e.g. "monthly salary"."""
    cap = label[0].upper() + label[1:]
    text = strip_money_text(raw)
    if not text:
        return None, f"Enter your {label}."
    if not _NUMBER.match(text):
        return None, f"{cap} must be a number, like 85000."
    value = Decimal(text)
    if value <= 0:
        return None, f"{cap} must be more than zero."
    if value != value.quantize(Decimal("0.01")):
        return None, f"{cap} can have at most 2 decimal places."
    if value > MAX_MONEY:
        return None, f"{cap} is too large."
    return value.quantize(Decimal("0.01")), None


def ctc_below_twelve_months(salary: Decimal | None, ctc: Decimal | None) -> bool:
    """FR-3: warn (never block) when annual CTC < 12 x monthly take-home."""
    return salary is not None and ctc is not None and ctc < salary * 12
