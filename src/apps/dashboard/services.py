"""Dashboard calculations (T-047, T-049). Money is Decimal throughout.

Type rules (arch s.4): earnings = transactions of type "income"; spending = type "expense";
"transfer" and "investment" rows are excluded from both. Net savings = earnings - spending and may
be negative (a deficit). Net savings and investment P/L are never combined (decisions.md).
No logging here: amounts must never reach a log.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, DecimalField, Q, Sum
from django.db.models.functions import Coalesce, TruncMonth

from apps.ledger.models import Transaction

ZERO = Decimal("0.00")
_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
TREND_MONTHS = 6


@dataclass(frozen=True)
class Totals:
    earnings: Decimal
    spending: Decimal
    count: int  # earnings + spending rows in the period (0 means nothing to show)

    @property
    def net_savings(self) -> Decimal:
        return self.earnings - self.spending

    @property
    def shortfall(self) -> Decimal:
        """How much more was spent than earned (0 when not in deficit)."""
        return -self.net_savings if self.net_savings < 0 else ZERO

    @property
    def is_deficit(self) -> bool:
        return self.net_savings < 0

    @property
    def kept_percent(self) -> Decimal | None:
        """Share of earnings kept, 1 decimal place; None when earnings are 0 (no divide by zero)."""
        if self.earnings <= 0:
            return None
        return (self.net_savings / self.earnings * 100).quantize(Decimal("0.1"))


def month_bounds(year: int, month: int) -> tuple[date, date]:
    """First day of the month and first day of the next month (half-open range)."""
    nxt = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return date(year, month, 1), nxt


def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def month_key(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def parse_month(raw: str | None, today: date) -> tuple[int, int]:
    """Month from ?month=YYYY-MM. Missing, malformed or future values fall back to the current
    month (FR-25: the picker defaults to the current month)."""
    match = _MONTH.match(raw or "")
    if match:
        year, month = int(match.group(1)), int(match.group(2))
        if year >= 2000 and (year, month) <= (today.year, today.month):
            return year, month
    return today.year, today.month


def _sum(kind: str) -> Any:
    return Coalesce(
        Sum("amount", filter=Q(type=kind)),
        ZERO,
        output_field=DecimalField(max_digits=16, decimal_places=2),
    )


def totals_for_month(user: Any, year: int, month: int) -> Totals:
    start, end = month_bounds(year, month)
    row = (
        Transaction.objects.for_user(user)
        .filter(txn_date__gte=start, txn_date__lt=end, type__in=("income", "expense"))
        .aggregate(
            earnings=_sum("income"),
            spending=_sum("expense"),
            count=Count("id"),
        )
    )
    return Totals(earnings=row["earnings"], spending=row["spending"], count=row["count"])


@dataclass(frozen=True)
class TrendMonth:
    year: int
    month: int
    totals: Totals

    @property
    def key(self) -> str:
        return month_key(self.year, self.month)

    @property
    def month_abbr(self) -> str:
        return date(self.year, self.month, 1).strftime("%b")


def trend(user: Any, year: int, month: int, months: int = TREND_MONTHS) -> list[TrendMonth]:
    """The selected month and the months before it, oldest first, in ONE query.
    Months with no rows still appear (with a count of 0) so the chart keeps its shape."""
    first_y, first_m = shift_month(year, month, -(months - 1))
    start = date(first_y, first_m, 1)
    _, end = month_bounds(year, month)
    rows = (
        Transaction.objects.for_user(user)
        .filter(txn_date__gte=start, txn_date__lt=end, type__in=("income", "expense"))
        .annotate(m=TruncMonth("txn_date"))
        .values("m")
        .annotate(earnings=_sum("income"), spending=_sum("expense"), count=Count("id"))
    )
    by_month = {(r["m"].year, r["m"].month): r for r in rows}
    out: list[TrendMonth] = []
    for i in range(months):
        y, m = shift_month(first_y, first_m, i)
        r = by_month.get((y, m))
        t = Totals(r["earnings"], r["spending"], r["count"]) if r else Totals(ZERO, ZERO, 0)
        out.append(TrendMonth(y, m, t))
    return out


def has_any_data(user: Any) -> bool:
    """True if the user has any earnings or spending row in any month (drives the empty state)."""
    return Transaction.objects.for_user(user).filter(type__in=("income", "expense")).exists()


# ---- Investments (T-048, T-111). Uses only the apps.investments P/L services. ----
# Net savings and investment P/L are NEVER combined (decisions.md). Holdings are snapshots: one
# latest row per holding, so "all time" is every holding as of its latest file, not a sum over time.


@dataclass(frozen=True)
class InvestmentView:
    rows: list[Any]  # (Holding, PL) pairs in scope
    all_time: Any  # PL over every holding (the KPI cards always show this)
    scoped: Any  # PL over the rows in scope (the card the toggle drives)
    as_of: date | None  # latest as_of_date over ALL holdings
    has_holdings: bool


def sum_pl(pls: Any) -> Any:
    """Combine several PLs (e.g. one asset group) with the shared P/L maths."""
    from apps.investments.services import profit_loss

    pls = list(pls)
    return profit_loss(sum((p.invested for p in pls), ZERO), sum((p.current for p in pls), ZERO))


def investments(user: Any, scope: str, year: int, month: int) -> InvestmentView:
    from apps.investments.services import holdings_with_pl, profit_loss, total_pl

    all_rows = holdings_with_pl(user)
    total = total_pl(user)
    if scope == "month":
        start, end = month_bounds(year, month)
        rows = [(h, p) for h, p in all_rows if start <= h.as_of_date < end]
        scoped = profit_loss(
            sum((p.invested for _, p in rows), ZERO), sum((p.current for _, p in rows), ZERO)
        )
    else:
        rows, scoped = all_rows, total
    as_of = max((h.as_of_date for h, _ in all_rows), default=None)
    return InvestmentView(rows, total, scoped, as_of, bool(all_rows))


# ---- Category breakdown (T-103) and click-through source rows (T-102). ----
# One rule for every figure: the same filter (user, half-open month range, type) feeds the
# dashboard figure AND the list behind it, so the list total equals the figure by construction.

KINDS = ("earnings", "spending", "net")
UNCATEGORISED = "Uncategorised"


@dataclass(frozen=True)
class CategorySlice:
    category_id: Any  # None = no category
    name: str
    amount: Decimal
    percent: Decimal  # share of the month's spending, 1 decimal place


def source_rows(user: Any, kind: str, year: int, month: int, category: Any = None) -> Any:
    """The exact rows behind a dashboard figure, oldest first.

    kind earnings = type income; spending = type expense (optionally one category; the string
    "none" means rows with no category); net = both (earnings minus spending).
    """
    if kind not in KINDS:
        raise ValueError(kind)
    start, end = month_bounds(year, month)
    types = {"earnings": ("income",), "spending": ("expense",), "net": ("income", "expense")}[kind]
    qs = Transaction.objects.for_user(user).filter(
        txn_date__gte=start, txn_date__lt=end, type__in=types
    )
    if category == "none":
        qs = qs.filter(category__isnull=True)
    elif category is not None:
        qs = qs.filter(category_id=category)
    return qs.select_related("category").order_by("txn_date", "created_at")


def rows_total(rows: Any, kind: str) -> Decimal:
    """Figure represented by `rows` (earnings, spending: sums; net: income minus expense)."""
    total = ZERO
    for r in rows:
        total += -r.amount if kind == "net" and r.type == "expense" else r.amount
    return total


def category_breakdown(user: Any, year: int, month: int) -> list[CategorySlice]:
    """Spending of the month per user category (re-categorised imports included), largest first.
    Rows with no category are one slice "Uncategorised". Slice amounts add up to total spending."""
    start, end = month_bounds(year, month)
    rows = list(
        Transaction.objects.for_user(user)
        .filter(txn_date__gte=start, txn_date__lt=end, type="expense")
        .values("category_id", "category__name")
        .annotate(total=Sum("amount"))
        .order_by()
    )
    grand = sum((r["total"] for r in rows), ZERO)
    out = [
        CategorySlice(
            r["category_id"],
            r["category__name"] or UNCATEGORISED,
            r["total"],
            (r["total"] / grand * 100).quantize(Decimal("0.1")) if grand else ZERO,
        )
        for r in rows
    ]
    out.sort(key=lambda s: (-s.amount, s.name))
    return out
