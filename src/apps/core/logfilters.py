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
    """PLACEHOLDER (T-115 seam): passes every record through unchanged.

    T-031 replaces the body so amounts, account numbers and file contents are never logged.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        return True


class RedactTokensFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = redact(message)
        if redacted != message:
            record.msg, record.args = redacted, None
        return True
