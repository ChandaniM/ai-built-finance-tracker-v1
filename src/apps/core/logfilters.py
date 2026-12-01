"""Log redaction (T-017, arch s.6: never log secrets).

Single-use tokens travel in URL paths (/accounts/reset/<token>/, /accounts/verify/<token>/).
Django logs the path of every 4xx ("Gone: /accounts/verify/<token>/"), so every handler that
writes logs gets this filter, which replaces the token segment with ***.
"""

from __future__ import annotations

import logging
import re

# Token segment after reset/ or verify/. Fixed words ("set-password", "resend") are kept.
_TOKEN_PATH = re.compile(
    r"(/accounts/(?:reset|verify)/)(?!(?:set-password|resend)(?:/|\b))[^/\s?\"']+"
)


def redact(text: str) -> str:
    return _TOKEN_PATH.sub(r"\1***", text)


class RedactSensitiveFilter(logging.Filter):
    """T-031 (NFR Privacy): amounts, account numbers, notes and file contents never reach a log.

    Rewrites the message (and any traceback text) of every record. It never drops a record.
    Patterns are deliberately broad: a false redaction is cheap, a leaked amount is not.
    """

    # Rupee-marked amounts: "₹1,25,000.50", "Rs. 250", "INR 250".
    _MONEY = re.compile(r"(?:₹|\bRs\.?|\bINR)\s*-?[0-9][0-9,]*(?:\.[0-9]+)?", re.IGNORECASE)
    # key=value / key: value / "key": "value" for sensitive field names (value to the next
    # separator; quoted values to the closing quote).
    _FIELD = re.compile(
        r"""(?P<k>["']?\b(?:amount|amt|balance|note|narration|description|"""
        r"""account(?:_?(?:number|no|num|last4))?|acct|iban|card(?:_?number)?|"""
        r"""content|contents|file_?content|raw)["']?\s*[:=]\s*)"""
        r"""(?P<v>"[^"]*"|'[^']*'|[^\s,;&)}\]]+)""",
        re.IGNORECASE,
    )
    # Free text (notes, narrations, file contents) can hold spaces: unquoted values run to the
    # end of the line.
    _TEXT_FIELD = re.compile(
        r"""(?P<k>["']?\b(?:note|narration|description|content|contents|file_?content|raw)"""
        r"""["']?\s*[:=]\s*)(?![\"'])[^\n]+""",
        re.IGNORECASE,
    )
    # Long digit runs (account / card numbers), with optional spaces or dashes between groups.
    _LONG_DIGITS = re.compile(r"\b\d(?:[ -]?\d){8,}\b")
    # Raw bytes literals, which is how file contents would show up in a repr.
    _BYTES = re.compile(r"""\bb(?:"[^"]*"|'[^']*')""")

    @classmethod
    def scrub(cls, text: str) -> str:
        text = cls._BYTES.sub("b'***'", text)
        text = cls._TEXT_FIELD.sub(lambda m: f"{m.group('k')}***", text)
        text = cls._FIELD.sub(lambda m: f"{m.group('k')}***", text)
        text = cls._MONEY.sub("***", text)
        return cls._LONG_DIGITS.sub("***", text)

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        cleaned = self.scrub(message)
        if cleaned != message:
            record.msg, record.args = cleaned, None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = self.scrub(record.exc_text)
        if record.stack_info:
            record.stack_info = self.scrub(record.stack_info)
        return True


class RedactTokensFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = redact(message)
        if redacted != message:
            record.msg, record.args = redacted, None
        return True
