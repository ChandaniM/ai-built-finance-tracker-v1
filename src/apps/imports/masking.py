"""Account number masking (T-041, NFR Privacy). OWNER: Track A.

Keeps the last 4 digits of anything that looks like an account number and hides the rest.
A digit run of 9 to 18 digits counts as an account number (Indian account numbers are 9 to 18
digits). Amounts (which carry commas or a decimal point), dates and short reference numbers are
left alone. Text that is already masked ("XXXXXX1234") is left alone.

Limits (honest): digits split by spaces or dashes ("1234 5678 9012") are not detected, and a long
payment reference (for example a 12-digit UPI reference) is masked too, because it cannot be told
apart from an account number.
"""

from __future__ import annotations

import re

KEEP = 4
MIN_DIGITS = 9
MAX_DIGITS = 18
_RUN = re.compile(rf"(?<![\d.,])(\d{{{MIN_DIGITS},{MAX_DIGITS}}})(?!\d|[.,]\d)")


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
    return _RUN.sub(lambda m: mask_account(m.group(1)), str(text))
