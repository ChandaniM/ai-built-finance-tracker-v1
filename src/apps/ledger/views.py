"""Ledger views (T-030): list + add, edit, delete with confirmation. Thin: logic is in services.

Nothing here logs. Amounts and notes must never reach a log (T-031).
"""

from __future__ import annotations

import re
from datetime import date

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.core.guards import consent_required

from . import services

_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


def _month_from(request: HttpRequest) -> tuple[int, int]:
    today = timezone.localdate()
    match = _MONTH.match(request.GET.get("month", ""))
    if match:
        year, month = int(match.group(1)), int(match.group(2))
        if (year, month) <= (today.year, today.month) and year >= 2000:
            return year, month
    return today.year, today.month


def _shift(year: int, month: int, delta: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def _key(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def _form_values(data) -> dict[str, str]:
    return {k: data.get(k, "") for k in ("date", "amount", "category", "note")}


def _error_items(errors: dict[str, str]) -> list[tuple[str, str]]:
    order = ("date", "amount", "category", "note")
    return [(k, errors[k]) for k in order if k in errors]


@consent_required
@require_http_methods(["GET", "POST"])
def index(request: HttpRequest) -> HttpResponse:
    """List of the month's manual expenses plus the Add form (POST adds)."""
    user = request.user
    categories = services.ensure_default_categories(user)
    year, month = _month_from(request)
    errors: dict[str, str] = {}
    form = {"date": timezone.localdate().strftime("%d/%m/%Y"), "amount": "", "note": ""}
    form["category"] = str(categories[0].pk)

    if request.method == "POST":
        cleaned = services.validate_expense(user, request.POST)
        if cleaned.ok:
            expense = services.add_expense(user, cleaned)
            messages.success(request, "Expense added.")
            return redirect(
                f"{request.path}?month={_key(expense.txn_date.year, expense.txn_date.month)}"
            )
        errors = cleaned.errors
        form = _form_values(request.POST)

    today = timezone.localdate()
    prev_y, prev_m = _shift(year, month, -1)
    next_y, next_m = _shift(year, month, 1)
    has_next = (next_y, next_m) <= (today.year, today.month)
    context = {
        "active": "expenses",
        "expenses": services.list_expenses(user, year, month),
        "total": services.month_total(user, year, month),
        "month_label": date(year, month, 1).strftime("%B %Y"),
        "prev_key": _key(prev_y, prev_m),
        "next_key": _key(next_y, next_m) if has_next else None,
        "month_key": _key(year, month),
        "categories": categories,
        "form": form,
        "errors": errors,
        "error_items": _error_items(errors),
    }
    return render(request, "ledger/index.html", context, status=400 if errors else 200)


@consent_required
@require_http_methods(["GET", "POST"])
def edit(request: HttpRequest, pk: str) -> HttpResponse:
    user = request.user
    expense = services.get_expense(user, pk)  # 404 for someone else's or a missing id
    categories = services.ensure_default_categories(user)
    errors: dict[str, str] = {}
    form = {
        "date": expense.txn_date.strftime("%d/%m/%Y"),
        "amount": f"{expense.amount:f}",
        "category": str(expense.category_id or ""),
        "note": expense.note,
    }
    if request.method == "POST":
        cleaned = services.validate_expense(user, request.POST)
        if cleaned.ok:
            services.update_expense(expense, cleaned)
            messages.success(request, "Expense saved.")
            return redirect(
                f"{_index_url()}?month={_key(cleaned.txn_date.year, cleaned.txn_date.month)}"
            )
        errors = cleaned.errors
        form = _form_values(request.POST)
    context = {
        "active": "expenses",
        "expense": expense,
        "categories": categories,
        "form": form,
        "errors": errors,
        "error_items": _error_items(errors),
    }
    return render(request, "ledger/edit.html", context, status=400 if errors else 200)


@consent_required
@require_http_methods(["GET", "POST"])
def delete(request: HttpRequest, pk: str) -> HttpResponse:
    """GET shows the confirmation page; only POST deletes."""
    expense = services.get_expense(request.user, pk)
    if request.method == "POST":
        key = _key(expense.txn_date.year, expense.txn_date.month)
        services.delete_expense(expense)
        messages.success(request, "Expense deleted.")
        return redirect(f"{_index_url()}?month={key}")
    return render(request, "ledger/delete.html", {"active": "expenses", "expense": expense})


def _index_url() -> str:
    return reverse("ledger:index")


@consent_required
@require_http_methods(["GET", "POST"])
def recategorise(request: HttpRequest, pk: str) -> HttpResponse:
    """Change only the category of a spending row (used for imported rows). Plain form POST."""
    user = request.user
    expense = services.get_spending_row(user, pk)
    key = _key(expense.txn_date.year, expense.txn_date.month)
    back = f"{_index_url()}?month={key}"
    if request.method == "POST":
        error = services.recategorise(user, expense, request.POST.get("category"), request)
        if error is None:
            messages.success(request, "Category changed.")
            return redirect(back)
        messages.error(request, error)
    categories = services.ensure_default_categories(user)
    return render(
        request,
        "ledger/recategorise.html",
        {"active": "expenses", "expense": expense, "categories": categories, "back": back},
        status=400 if request.method == "POST" else 200,
    )


@consent_required
@require_http_methods(["GET", "POST"])
def categories(request: HttpRequest) -> HttpResponse:
    """List, add. Rename and delete have their own pages."""
    user = request.user
    error = None
    name = ""
    if request.method == "POST":
        name, error = services.validate_category_name(user, request.POST.get("name"))
        if error is None:
            services.add_category(user, name)
            messages.success(request, "Category added.")
            return redirect("ledger:categories")
    context = {
        "active": "expenses",
        "rows": services.category_rows(user),
        "name": name,
        "error": error,
    }
    return render(request, "ledger/categories.html", context, status=400 if error else 200)


@consent_required
@require_http_methods(["GET", "POST"])
def category_rename(request: HttpRequest, pk: str) -> HttpResponse:
    user = request.user
    category = services.get_category(user, pk)
    error = None
    name = category.name
    if request.method == "POST":
        name, error = services.validate_category_name(user, request.POST.get("name"), category)
        if error is None:
            services.rename_category(category, name)
            messages.success(request, "Category renamed.")
            return redirect("ledger:categories")
    return render(
        request,
        "ledger/category_rename.html",
        {"active": "expenses", "category": category, "name": name, "error": error},
        status=400 if error else 200,
    )


@consent_required
@require_http_methods(["GET", "POST"])
def category_delete(request: HttpRequest, pk: str) -> HttpResponse:
    """GET confirms. Unused: POST deletes. Used: POST needs the move confirmation box."""
    user = request.user
    category = services.get_category(user, pk)
    blocked = services.can_delete(user, category)
    used = services.usage_count(user, category)
    error = blocked
    if request.method == "POST" and not blocked:
        error = services.delete_category(user, category, request.POST.get("move") == "yes")
        if error is None:
            messages.success(request, "Category deleted.")
            return redirect("ledger:categories")
    return render(
        request,
        "ledger/category_delete.html",
        {
            "active": "expenses",
            "category": category,
            "used": used,
            "error": error,
            "blocked": blocked,
        },
        status=400 if (error and request.method == "POST") else 200,
    )
