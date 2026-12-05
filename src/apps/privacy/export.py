"""Export my data (T-106): one ZIP of CSVs holding only the signed-in user's own rows.

Dates are dd/mm/yyyy, money is a plain 2-decimal number (no rupee sign). Every text cell that
starts with = + - @ (or a tab / carriage return) gets a leading apostrophe so a spreadsheet
shows it as text and never runs it as a formula (arch s.6). Salary slip contents and the
original statement files are NOT exported; import batches are metadata only (no parsed rows).
"""

import csv
import io
import zipfile
from datetime import date, datetime
from decimal import Decimal

from apps.imports.models import ImportBatch
from apps.investments.models import Holding
from apps.ledger.models import Category, Transaction
from apps.profiles.models import get_profile
from apps.salary.models import SalaryMatch

FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def safe_text(value) -> str:
    """Text cell: neutralise a leading formula character."""
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_STARTS) else text


def money(value: Decimal | None) -> str:
    return "" if value is None else f"{Decimal(value):.2f}"


def dmy(value: date | datetime | None) -> str:
    if value is None:
        return ""
    return value.strftime("%d/%m/%Y")


def _csv(header: list[str], rows) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()


def build_files(user) -> dict[str, str]:
    """File name -> CSV text, for this user only (every query goes through for_user)."""
    profile = get_profile(user)
    profile_rows = (
        [
            [
                safe_text(profile.name),
                profile.age,
                money(profile.monthly_take_home),
                money(profile.annual_ctc),
                safe_text(profile.employer_name),
            ]
        ]
        if profile
        else []
    )
    cats = Category.objects.for_user(user).order_by("position", "name")
    txns = (
        Transaction.objects.for_user(user)
        .select_related("category")
        .order_by("txn_date", "created_at", "id")
    )
    holdings = Holding.objects.for_user(user).order_by("as_of_date", "name_or_symbol", "id")
    batches = ImportBatch.objects.for_user(user).order_by("created_at", "id")
    salary_matches = SalaryMatch.objects.for_user(user).select_related("transaction")
    return {
        "profile.csv": _csv(
            ["name", "age", "monthly_take_home", "annual_ctc", "employer_name"], profile_rows
        ),
        "salary_matches.csv": _csv(
            ["date", "credited", "status", "difference"],
            [
                [
                    dmy(m.transaction.txn_date),
                    money(m.transaction.amount),
                    m.status,
                    money(m.difference),
                ]
                for m in sorted(salary_matches, key=lambda m: (m.transaction.txn_date, m.pk))
            ],
        ),
        "transactions.csv": _csv(
            ["date", "type", "direction", "amount", "category", "note", "source"],
            [
                [
                    dmy(t.txn_date),
                    t.type,
                    t.direction,
                    money(t.amount),
                    safe_text(t.category.name if t.category else ""),
                    safe_text(t.note),
                    t.source,
                ]
                for t in txns
            ],
        ),
        "holdings.csv": _csv(
            ["asset_type", "name_or_symbol", "units", "invested_amount", "current_value", "as_of"],
            [
                [
                    h.asset_type,
                    safe_text(h.name_or_symbol),
                    f"{h.units_or_qty:.4f}",
                    money(h.invested_amount),
                    money(h.current_value),
                    dmy(h.as_of_date),
                ]
                for h in holdings
            ],
        ),
        "categories.csv": _csv(
            ["name", "is_default", "position"],
            [[safe_text(c.name), "yes" if c.is_default else "no", c.position] for c in cats],
        ),
        "import_batches.csv": _csv(
            ["kind", "status", "source_format", "row_count", "error_count", "created", "committed"],
            [
                [
                    b.kind,
                    b.status,
                    b.source_format,
                    b.row_count,
                    b.error_count,
                    dmy(b.created_at),
                    dmy(b.committed_at),
                ]
                for b in batches
            ],
        ),
    }


def build_zip(user) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in build_files(user).items():
            zf.writestr(name, text.encode("utf-8"))
    return buf.getvalue()
