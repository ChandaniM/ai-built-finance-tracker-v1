"""Salary matching (T-119). Owner rule 2026-12-05: the salary comes from the slip and must match
what the company actually credits. Match the company name AND the amount.

Candidates: the user's imported CREDIT rows whose description contains the employer name,
compared case-insensitively, ignoring spaces, punctuation and company suffixes (PVT, PRIVATE,
LTD, LIMITED, LLP). Amount equal to the profile take-home: VERIFIED. Any other amount: DIFFERS,
and the user accepts or rejects it. If a month has an exact credit, only that credit is kept for
the month (other credits from the same company that month, such as a bonus, are not flagged).

`sync_matches` is idempotent and is called after a bank import commits and after the employer
name or salary changes. A user's accept/reject is kept while the difference stays the same.
Nothing here logs an amount.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.db import transaction

from apps.ledger.models import Transaction
from apps.profiles.models import get_profile

from .models import SalaryMatch

SUFFIXES = frozenset({"pvt", "private", "ltd", "limited", "llp"})
MIN_KEY = 2  # a 1-letter employer name would match everything
_NON_ALNUM = re.compile(r"[^0-9a-z]+")


def normalise(text: str | None) -> str:
    """Lower case, drop company suffix words, then drop every space and punctuation mark."""
    words = _NON_ALNUM.sub(" ", (text or "").lower()).split()
    return "".join(w for w in words if w not in SUFFIXES)


def _candidates(user: Any, employer: str) -> list[Transaction]:
    key = normalise(employer)
    if len(key) < MIN_KEY:
        return []
    credits = Transaction.objects.for_user(user).filter(direction="in", source="import")
    return [t for t in credits.order_by("txn_date", "created_at") if key in normalise(t.note)]


def _wanted(candidates: list[Transaction], take_home: Decimal) -> dict[Any, tuple[str, Decimal]]:
    """Transaction id -> (status, difference). One exact credit per month wins."""
    by_month: dict[tuple[int, int], list[Transaction]] = {}
    for t in candidates:
        by_month.setdefault((t.txn_date.year, t.txn_date.month), []).append(t)
    out: dict[Any, tuple[str, Decimal]] = {}
    for rows in by_month.values():
        exact = [t for t in rows if t.amount == take_home]
        if exact:
            out[exact[0].pk] = (SalaryMatch.VERIFIED, Decimal("0.00"))
            continue
        for t in rows:
            out[t.pk] = (SalaryMatch.DIFFERS, t.amount - take_home)
    return out


@transaction.atomic
def sync_matches(user: Any) -> int:
    """Bring the user's SalaryMatch rows in line with their credits, employer and take-home.
    Returns how many matches exist afterwards."""
    profile = get_profile(user)
    existing = {m.transaction_id: m for m in SalaryMatch.objects.for_user(user)}
    if profile is None or not profile.employer_name.strip():
        SalaryMatch.objects.for_user(user).delete()
        return 0
    wanted = _wanted(_candidates(user, profile.employer_name), profile.monthly_take_home)
    for txn_id, match in existing.items():
        if txn_id not in wanted:
            match.delete()
    for txn_id, (status, diff) in wanted.items():
        match = existing.get(txn_id)
        if match is None:
            SalaryMatch.objects.create(
                user=user, transaction_id=txn_id, status=status, difference=diff
            )
            continue
        decided = match.status in (SalaryMatch.ACCEPTED, SalaryMatch.REJECTED)
        if decided and status == SalaryMatch.DIFFERS and match.difference == diff:
            continue  # the user's decision still applies to the same difference
        if (match.status, match.difference) != (status, diff):
            match.status, match.difference = status, diff
            match.save(update_fields=["status", "difference"])
    return len(wanted)


def decide(match: SalaryMatch, accept: bool) -> bool:
    """Accept or reject a difference. Returns False (nothing changed) for a verified match."""
    if match.status == SalaryMatch.VERIFIED:
        return False
    match.status = SalaryMatch.ACCEPTED if accept else SalaryMatch.REJECTED
    match.save(update_fields=["status"])
    return True


@dataclass
class MonthCard:
    state: str  # verified | differs | accepted | rejected | none | no_employer
    employer: str = ""
    match: SalaryMatch | None = None
    amount: Decimal | None = None  # what was credited
    difference: Decimal | None = None  # absolute
    higher: bool = False  # credited more than the take-home
    expected: Decimal | None = None  # profile take-home, shown only for "none" (not verified)


def card_for_month(user: Any, profile: Any, year: int, month: int) -> MonthCard:
    """What the dashboard Salary card shows for one month."""
    employer = (profile.employer_name or "").strip()
    if not employer:
        return MonthCard("no_employer")
    matches = [
        m
        for m in SalaryMatch.objects.for_user(user)
        .filter(transaction__txn_date__year=year, transaction__txn_date__month=month)
        .select_related("transaction")
        .order_by("transaction__txn_date", "created_at")
    ]
    for state in (
        SalaryMatch.VERIFIED,
        SalaryMatch.ACCEPTED,
        SalaryMatch.DIFFERS,
        SalaryMatch.REJECTED,
    ):
        for m in matches:
            if m.status == state:
                return MonthCard(
                    state,
                    employer,
                    m,
                    m.transaction.amount,
                    abs(m.difference),
                    m.difference > 0,
                )
    return MonthCard("none", employer, expected=profile.monthly_take_home)
