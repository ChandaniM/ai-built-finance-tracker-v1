"""Account number masking (T-041, NFR Privacy). OWNER: Track A.

Keeps the last 4 digits of anything that looks like an account number and hides the rest.
A digit run of 9 to 18 digits counts as an account number (Indian account numbers are 9 to 18
digits). Amounts (which carry commas or a decimal point), dates and short reference numbers are
left alone. Text that is already masked ("XXXXXX1234") is left alone.

Decision (S4, see docs/decisions.md): runs of 5 to 8 digits are NOT masked. Indian account
numbers are 9 to 18 digits, while 5 to 8 digits are far more often a date (01102026), a cheque
number or a short reference; masking those would damage the descriptions the user needs to
recognise a row. Digits written in groups split by one space or dash ("1234 5678 9012") are
masked when the groups add up to 9 to 18 digits.

Limits (honest): a long payment reference (for example a 12-digit UPI reference) is masked too,
because it cannot be told apart from an account number; an 8-digit or shorter account number
(rare, some old co-operative bank accounts) is not masked.
"""

from __future__ import annotations

import re

KEEP = 4
MIN_DIGITS = 9
MAX_DIGITS = 18
_RUN = re.compile(rf"(?<![\d.,])(\d{{{MIN_DIGITS},{MAX_DIGITS}}})(?!\d|[.,]\d)")
# Digits written in groups of 3 to 6 split by one space or dash ("1234 5678 9012",
# "5010-0123-4567"). Groups of 1-2 digits (dd-mm-yyyy dates) never match.
_GROUPED = re.compile(r"(?<![\d.,-])(\d{3,6}(?:[ -]\d{3,6})+)(?![\d]|[.,]\d|[ -]\d)")


def _mask_grouped(match: re.Match) -> str:
    text = match.group(1)
    if MIN_DIGITS <= len(re.sub(r"\D", "", text)) <= MAX_DIGITS:
        return mask_account(text)
    return text


def mask_account(number: object) -> str:
    """Mask one account number: all but the last 4 digits become X. Fewer than 5 digits are
    masked entirely, so a short value never reveals itself."""
    digits = re.sub(r"\D", "", "" if number is None else str(number))
    if not digits:
        return ""
    if len(digits) <= KEEP:
        return "X" * len(digits)
    return "X" * (len(digits) - KEEP) + digits[-KEEP:]


def mask_account_numbers(text: object) -> str:
    """Mask every account-number-like digit run inside free text (a statement description)."""
    if text is None:
        return ""
    out = _RUN.sub(lambda m: mask_account(m.group(1)), str(text))
    return _GROUPED.sub(_mask_grouped, out)
