"""Investment profit/loss (T-045, FR-15, US-4).

P/L = current value - invested, in INR; P/L % = P/L / invested * 100, rounded ROUND_HALF_UP to
2 decimals. When invested is zero the percentage is undefined: `pct` is None (show "n/a"), never
a division. `direction` is text so a loss is never shown by colour alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import transaction

from .models import Holding

TWO = Decimal("0.01")


@dataclass(frozen=True)
class PL:
    invested: Decimal
    current: Decimal
    pl: Decimal  # INR, negative for a loss
    pct: Decimal | None  # None when invested is zero

    @property
    def direction(self) -> str:
        return "Profit" if self.pl > 0 else "Loss" if self.pl < 0 else "No change"


def profit_loss(invested: Decimal, current: Decimal) -> PL:
    invested, current = Decimal(invested), Decimal(current)
    pl = (current - invested).quantize(TWO)
    pct = None
    if invested != 0:
        pct = (pl / invested * 100).quantize(TWO, rounding=ROUND_HALF_UP)
    return PL(invested=invested, current=current, pl=pl, pct=pct)


def upsert_holding(user: Any, *, as_of_date: date, **fields: Any) -> str:
    """Snapshot import of one holding. `fields`: asset_type, name_or_symbol, units_or_qty,
    invested_amount, current_value, and optionally import_batch, dedupe_hash.
    Returns "created", "replaced" (same or later as_of_date) or "skipped" (an older file never
    overwrites a newer row)."""
    key = {"asset_type": fields.pop("asset_type"), "name_or_symbol": fields.pop("name_or_symbol")}
    with transaction.atomic():
        existing = Holding.objects.for_user(user).select_for_update().filter(**key).first()
        if existing is None:
            Holding.objects.create(user=user, as_of_date=as_of_date, **key, **fields)
            return "created"
        if as_of_date < existing.as_of_date:
            return "skipped"
        for name, value in {**fields, "as_of_date": as_of_date}.items():
            setattr(existing, name, value)
        existing.save()
        return "replaced"


def holding_pl(holding: Holding) -> PL:
    return profit_loss(holding.invested_amount, holding.current_value)


def holdings_with_pl(user: Any) -> list[tuple[Holding, PL]]:
    """Every holding of this user with its own P/L (for the dashboard holdings table, T-114)."""
    return [(h, holding_pl(h)) for h in Holding.objects.for_user(user)]


def total_pl(user: Any) -> PL:
    """Total P/L over all of this user's holdings. No holdings -> all zero and pct None."""
    invested = Decimal("0.00")
    current = Decimal("0.00")
    for h in Holding.objects.for_user(user):
        invested += h.invested_amount
        current += h.current_value
    return profit_loss(invested, current)
