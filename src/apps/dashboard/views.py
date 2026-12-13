"""Dashboard view (T-050, T-052): earnings, spending, net savings, 6-month trend, empty state.

Investment figures are Sprint 6 (T-111) and are deliberately not here. Nothing logs amounts.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from django.contrib import messages
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.guards import consent_required
from apps.core.scoped import get_for_user_or_404
from apps.investments.models import Holding
from apps.ledger.models import Category
from apps.privacy import audit
from apps.privacy.models import AuditEvent
from apps.profiles.models import Profile, get_profile
from apps.salary import services as salary_services

from . import charts, services
from .templatetags.pl import format_inr2

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]  # fmt: skip


def month_label(year: int, month: int) -> str:
    return f"{MONTH_NAMES[month - 1]} {year}"


def greeting(hour: int) -> str:
    """Time-of-day greeting, same cut-offs as the prototype."""
    if hour < 5:
        return "Good night"
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening" if hour < 21 else "Good night"


def render_dashboard(request: HttpRequest, profile: Profile) -> HttpResponse:
    """Shared by "/" (apps.core.views.home, after the onboarding redirects) and /dashboard/."""
    user = request.user
    today = timezone.localdate()
    year, month = services.parse_month(request.GET.get("month"), today)
    first_name = (profile.name or "").split(" ")[0]
    context: dict[str, Any] = {
        "active": "dashboard",
        "skipped_step2": profile.onboarding_step == Profile.STEP2_SKIPPED,
        "first_name": first_name,
        "greeting": greeting(timezone.localtime().hour),
        "back_key": services.month_key(today.year, today.month)
        if (year, month) != (today.year, today.month)
        else None,
        "back_name": MONTH_NAMES[today.month - 1],
        "month_label": month_label(year, month),
        "month_key": services.month_key(year, month),
    }
    has_ledger = services.has_any_data(user)
    scope = "month" if request.GET.get("scope") == "month" else "all"
    inv = services.investments(user, scope, year, month)
    context.update(
        inv=inv, scope=scope, has_ledger=has_ledger, month_short=MONTH_NAMES[month - 1][:3]
    )
    if not has_ledger and not inv.has_holdings:
        context["state"] = "empty"  # FR-17: no figures at all, guidance only
        return render(request, "dashboard/index.html", context)

    context["salary"] = salary_services.card_for_month(user, profile, year, month)  # T-119
    totals = services.totals_for_month(user, year, month)
    py, pm = services.shift_month(year, month, -1)
    ny, nm = services.shift_month(year, month, 1)
    span = 12 if request.GET.get("range") == "12" else services.TREND_MONTHS
    trend_months = services.trend(user, year, month, span)
    context.update(
        prev_key=services.month_key(py, pm),
        next_key=services.month_key(ny, nm) if (ny, nm) <= (today.year, today.month) else None,
        trend=_trend_rows(trend_months, year, month),
        span=span,
        chart_sets=[
            {
                "cls": cls,
                "sfx": sfx,
                "es": charts.earn_spend_chart(trend_months, w),
                "net": charts.net_chart(trend_months, w),
            }
            for cls, sfx, w in charts.VARIANTS
        ],
    )
    if totals.count == 0:
        context["state"] = "no_month"  # data exists, but not in this month (screen 19)
        return render(request, "dashboard/index.html", context)

    prev = services.totals_for_month(user, py, pm)
    delta = totals.net_savings - prev.net_savings if prev.count else None
    slices = services.category_breakdown(user, year, month)
    context.update(
        slices=list(zip(slices, charts.donut(slices), strict=True)),
        slices_total=totals.spending,
        donut_size=_donut_text_size(totals.spending),
        state="data",
        totals=totals,
        delta=abs(delta) if delta is not None else None,
        delta_up=delta is not None and delta >= 0,
        prev_name=MONTH_NAMES[pm - 1],
        month_name=MONTH_NAMES[month - 1],
        kept_bar=_kept_bar(totals),
    )
    return render(request, "dashboard/index.html", context)


def _kept_bar(totals: services.Totals) -> int:
    """Bar fill 0..100: share of earnings kept; 0 for a deficit or no earnings."""
    pct = totals.kept_percent
    if pct is None or pct <= 0:
        return 0
    return int(min(pct, Decimal(100)))


def _width(value: Decimal, peak: Decimal) -> int:
    if peak <= 0 or value <= 0:
        return 0
    return max(1, int(value / peak * 100))


def _donut_text_size(total: Decimal) -> str:
    """Centre figure size class so a long amount fits inside the ring."""
    n = len(format_inr2(total))
    return "s" if n >= 12 else "m" if n >= 10 else "l"


def _trend_rows(months: list[services.TrendMonth], year: int, month: int) -> list[dict[str, Any]]:
    return [
        {
            "key": t.key,
            "name": MONTH_NAMES[t.month - 1][:3],
            "full": month_label(t.year, t.month),
            "has": t.totals.count > 0,
            "totals": t.totals,
            "current": (t.year, t.month) == (year, month),
        }
        for t in months
    ]


@consent_required
def rows(request: HttpRequest) -> HttpResponse:
    """T-102: the exact source rows behind one dashboard figure; the total equals the figure.

    ?kind=earnings|spending|net, ?month=YYYY-MM, ?cat=<category id>|none (spending only).
    Read-only. Anything unknown or not the user's gives 404.
    """
    kind = request.GET.get("kind", "")
    if kind not in services.KINDS:
        raise Http404
    year, month = services.parse_month(request.GET.get("month"), timezone.localdate())
    cat = request.GET.get("cat")
    cat_name = None
    if cat is not None:
        if kind != "spending":
            raise Http404
        if cat == "none":
            cat_name = services.UNCATEGORISED
        else:
            try:
                cat = str(uuid.UUID(cat))
            except ValueError:
                raise Http404 from None
            found = Category.objects.for_user(request.user).filter(pk=cat).first()
            if found is None:
                raise Http404
            cat_name = found.name
    items = list(services.source_rows(request.user, kind, year, month, cat))
    title = {"earnings": "Earnings", "spending": "Spending", "net": "Net savings"}[kind]
    if cat_name:
        title = f"{title}: {cat_name}"
    return render(
        request,
        "dashboard/rows.html",
        {
            "active": "dashboard",
            "items": items,
            "kind": kind,
            "title": title,
            "month_label": month_label(year, month),
            "month_key": services.month_key(year, month),
            "total": services.rows_total(items, kind),
            "earn_total": services.rows_total([r for r in items if r.type == "income"], "earnings"),
            "spend_total": services.rows_total(
                [r for r in items if r.type == "expense"], "spending"
            ),
        },
    )


@consent_required
def investments_page(request: HttpRequest) -> HttpResponse:
    """Sidebar "Investments" (screen 23): holdings grouped as SIPs and stocks, latest snapshot
    each, with as_of_date. Replaces the core placeholder (T-114)."""
    inv = services.investments(
        request.user, "all", *services.parse_month(None, timezone.localdate())
    )
    groups = []
    for key, title in (("mutual_fund", "SIPs and mutual funds"), ("stock", "Stocks")):
        rows = [(h, p) for h, p in inv.rows if h.asset_type == key]
        if rows:
            groups.append(
                {"title": title, "rows": rows, "total": services.sum_pl(p for _, p in rows)}
            )
    context = {"active": "investments", "inv": inv, "groups": groups}
    return render(request, "dashboard/investments.html", context)


@consent_required
def index(request: HttpRequest) -> HttpResponse:
    profile = get_profile(request.user)
    if profile is None or profile.onboarding_step == Profile.STEP1_SAVED:
        return redirect("home")  # home owns the onboarding resume rules
    return render_dashboard(request, profile)


@consent_required
@require_POST
def remove_holding(request: HttpRequest, holding_id) -> HttpResponse:
    """Removes one holding the user has sold. Holdings are snapshots that a newer file only
    adds to or updates, so a sold fund stayed on the dashboard forever and overstated
    investments. Another user's holding id gives 404. Only the id goes to the audit log."""
    holding = get_for_user_or_404(Holding, request.user, id=holding_id)
    name = holding.name_or_symbol
    audit.record(AuditEvent.HOLDING_DELETE, user=request.user, obj=holding, request=request)
    holding.delete()
    messages.success(request, f"{name} removed. Uploading a newer file that lists it adds it back.")
    return redirect("dashboard:investments")
