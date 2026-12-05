"""Ledger services (business logic; views stay thin).

Manual expense = Transaction(type="expense", direction="out", source="manual").
Money is Decimal. Indian digit grouping ("1,25,000"), a rupee sign and spaces are stripped
BEFORE parsing. Nothing here logs: amounts and notes must never reach a log (T-031).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import QuerySet, Sum
from django.http import Http404

from apps.core.scoped import get_for_user_or_404

from .models import DEFAULT_CATEGORIES, Category, Transaction

MAX_AMOUNT = Decimal("999999999999.99")  # numeric(14,2)
MAX_NOTE = 200
AMOUNT_ERROR = "Amount must be a number above zero."
_NUMBER = re.compile(r"^(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")


def ensure_default_categories(user: Any) -> list[Category]:
    """Give `user` the default categories if they have none yet. Safe to call every request."""
    existing = Category.objects.for_user(user)
    if existing.exists():
        return list(existing)
    with transaction.atomic():
        for position, name in enumerate(DEFAULT_CATEGORIES):
            # unscoped() on purpose: get_or_create is not on the scoped API; user is set here.
            Category.objects.unscoped().get_or_create(
                user=user, name=name, defaults={"is_default": True, "position": position}
            )
    return list(Category.objects.for_user(user))


def parse_amount(raw: str | None) -> tuple[Decimal | None, str | None]:
    text = re.sub(r"[,\s₹]", "", raw or "")
    for prefix in ("INR", "Rs."):
        text = text.replace(prefix, "")
    if not text or not _NUMBER.match(text):
        return None, AMOUNT_ERROR
    value = Decimal(text)
    if value <= 0:
        return None, AMOUNT_ERROR
    if value != value.quantize(Decimal("0.01")):
        return None, "Amount can have at most 2 decimal places."
    if value > MAX_AMOUNT:
        return None, "Amount is too large."
    return value.quantize(Decimal("0.01")), None


def parse_date(raw: str | None) -> tuple[date | None, str | None]:
    """dd/mm/yyyy only (arch s.7: shown dd/mm/yyyy)."""
    text = (raw or "").strip()
    try:
        if not re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", text):
            raise ValueError
        return datetime.strptime(text, "%d/%m/%Y").date(), None
    except ValueError:
        return None, "Enter a real date as dd/mm/yyyy, like 27/11/2026."


@dataclass
class ExpenseInput:
    txn_date: date | None = None
    amount: Decimal | None = None
    category: Category | None = None
    note: str = ""
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_expense(user: Any, data: Any) -> ExpenseInput:
    """Validate raw POST-like data (`.get`). Category must be one of the user's own."""
    out = ExpenseInput()
    out.txn_date, err = parse_date(data.get("date"))
    if err:
        out.errors["date"] = err
    out.amount, err = parse_amount(data.get("amount"))
    if err:
        out.errors["amount"] = err
    try:
        out.category = Category.objects.for_user(user).get(pk=data.get("category"))
    except (Category.DoesNotExist, ValidationError, ValueError, TypeError):
        out.errors["category"] = "Choose a category from the list."
    out.note = " ".join((data.get("note") or "").split())
    if len(out.note) > MAX_NOTE:
        out.errors["note"] = f"Note can be {MAX_NOTE} characters at most."
    return out


def add_expense(user: Any, cleaned: ExpenseInput) -> Transaction:
    return Transaction.objects.create(
        user=user,
        txn_date=cleaned.txn_date,
        amount=cleaned.amount,
        category=cleaned.category,
        note=cleaned.note,
        type="expense",
        direction="out",
        source="manual",
    )


def get_expense(user: Any, pk: Any) -> Transaction:
    """Another user's expense, an import row or a missing id all give 404."""
    try:
        obj = get_for_user_or_404(Transaction, user, pk=pk)
    except ValidationError as exc:  # malformed uuid in the URL
        raise Http404 from exc
    if obj.source != "manual" or obj.type != "expense":
        raise Http404
    return obj


def update_expense(expense: Transaction, cleaned: ExpenseInput) -> Transaction:
    expense.txn_date = cleaned.txn_date
    expense.amount = cleaned.amount
    expense.category = cleaned.category
    expense.note = cleaned.note
    expense.save(update_fields=["txn_date", "amount", "category", "note"])
    return expense


def delete_expense(expense: Transaction) -> None:
    expense.delete()


def list_expenses(user: Any, year: int, month: int) -> QuerySet[Transaction]:
    """ALL spending of one month (manual and imported), newest first.

    Same rule as the dashboard: type "expense", any source. Income is not listed here.
    """
    return (
        Transaction.objects.for_user(user)
        .filter(type="expense", txn_date__year=year, txn_date__month=month)
        .select_related("category")
    )


def month_total(user: Any, year: int, month: int) -> Decimal:
    total = list_expenses(user, year, month).aggregate(t=Sum("amount"))["t"]
    return total or Decimal("0.00")


# ---- T-104: re-categorise imported rows, manage categories --------------------------------

MAX_CATEGORY_NAME = 50


def get_spending_row(user: Any, pk: Any) -> Transaction:
    """Any of the user's expense rows (manual or imported). Others' rows / bad ids give 404."""
    try:
        obj = get_for_user_or_404(Transaction, user, pk=pk)
    except ValidationError as exc:
        raise Http404 from exc
    if obj.type != "expense":
        raise Http404
    return obj


def recategorise(
    user: Any, expense: Transaction, category_id: Any, request: Any = None
) -> str | None:
    """Change ONLY the category. Returns an error text, or None on success."""
    try:
        category = Category.objects.for_user(user).get(pk=category_id)
    except (Category.DoesNotExist, ValidationError, ValueError, TypeError):
        return "Choose a category from the list."
    if expense.category_id == category.pk:
        return None
    from apps.privacy import audit
    from apps.privacy.models import AuditEvent

    with transaction.atomic():
        expense.category = category
        expense.save(update_fields=["category"])
        # ids only: no amount, note or category name
        audit.record(AuditEvent.CATEGORY_CHANGE, user=user, obj=expense, request=request)
    return None


def get_category(user: Any, pk: Any) -> Category:
    try:
        return get_for_user_or_404(Category, user, pk=pk)
    except ValidationError as exc:
        raise Http404 from exc


def category_rows(user: Any) -> list[tuple[Category, int]]:
    """Each category with the number of the user's transactions that use it."""
    counts: dict[Any, int] = {}
    for cid in Transaction.objects.for_user(user).values_list("category_id", flat=True):
        counts[cid] = counts.get(cid, 0) + 1
    return [(c, counts.get(c.pk, 0)) for c in ensure_default_categories(user)]


def validate_category_name(
    user: Any, raw: str | None, exclude: Category | None = None
) -> tuple[str, str | None]:
    name = " ".join((raw or "").split())
    if not name:
        return name, "Enter a category name."
    if len(name) > MAX_CATEGORY_NAME:
        return name, f"Name can be {MAX_CATEGORY_NAME} characters at most."
    clash = Category.objects.for_user(user).filter(name__iexact=name)
    if exclude is not None:
        clash = clash.exclude(pk=exclude.pk)
    if clash.exists():
        return name, "You already have a category with that name."
    return name, None


def add_category(user: Any, name: str) -> Category:
    ensure_default_categories(user)
    rows = Category.objects.for_user(user)
    other = rows.filter(name="Other").first()
    if other:  # keep "Other" last: the new one takes its slot
        position = other.position
        Category.objects.unscoped().filter(pk=other.pk).update(position=position + 1)
    else:
        position = max((c.position for c in rows), default=-1) + 1
    return Category.objects.unscoped().create(user=user, name=name, position=position)


def rename_category(category: Category, name: str) -> Category:
    category.name = name
    category.save(update_fields=["name"])
    return category


def can_delete(user: Any, category: Category) -> str | None:
    """None if deletable, else the reason. Never below one category; 'Other' is the
    fallback bucket and stays."""
    if Category.objects.for_user(user).count() <= 1:
        return "You need at least one category."
    if category.name == "Other":
        return "Other is where moved expenses go, so it stays. You can rename it."
    return None


def usage_count(user: Any, category: Category) -> int:
    return Transaction.objects.for_user(user).filter(category=category).count()


def delete_category(user: Any, category: Category, move_to_other: bool) -> str | None:
    """Delete when unused; if used, only with move_to_other (expenses go to 'Other')."""
    reason = can_delete(user, category)
    if reason:
        return reason
    used = usage_count(user, category)
    with transaction.atomic():
        if used:
            if not move_to_other:
                return "This category has expenses. Confirm to move them to Other first."
            other, _ = Category.objects.unscoped().get_or_create(
                user=user, name="Other", defaults={"position": 99}
            )
            Transaction.objects.unscoped().filter(user=user, category=category).update(
                category=other
            )
        category.delete()
    return None
