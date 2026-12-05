"""Geometry for the server-rendered SVG charts (T-103, T-107). No JavaScript, no library.

Only drawing positions are floats; every amount stays Decimal and is formatted in the template.
Colour is never the only signal: donut segments carry numbers, spending bars are hatched, deficit
bars hang below the zero line, are hatched and carry a minus sign. The data table next to each
chart carries every figure.
"""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from .services import CategorySlice, TrendMonth

PALETTE = 6  # --ch-1 .. --ch-6, cycled when there are more categories
W, H = 720, 280
LEFT, RIGHT, TOP, BOTTOM = 56, 12, 28, 34


def compact(value: Decimal) -> str:
    """Short axis label in the Indian style: 1.5k, 2L, 1Cr. Whole rupees below 1,000."""
    v = abs(Decimal(value))
    for size, suffix in (
        (Decimal(10_000_000), "Cr"),
        (Decimal(100_000), "L"),
        (Decimal(1000), "k"),
    ):
        if v >= size:
            text = f"{v / size:.1f}".rstrip("0").rstrip(".")
            return f"{text}{suffix}"
    return f"{int(v)}"


def donut(slices: list[CategorySlice]) -> list[dict[str, Any]]:
    """Ring segments on a circle of circumference 100 (r = 15.9155) in a 42 x 42 viewBox."""
    out: list[dict[str, Any]] = []
    cumulative = 0.0
    for i, s in enumerate(slices):
        share = float(s.percent)
        length = max(share - 0.8, 0.1) if len(slices) > 1 else 100.0
        mid = (cumulative + share / 2) / 100 * 2 * math.pi - math.pi / 2
        out.append(
            {
                "n": i + 1,
                "tone": i % PALETTE + 1,
                "dash": round(length, 2),
                "gap": round(100 - length, 2),
                "offset": round(25 - cumulative, 2),
                "lx": round(21 + 15.9155 * math.cos(mid), 2),
                "ly": round(21 + 15.9155 * math.sin(mid) + 1, 2),
                "label": share >= 5,  # the number sits in the ring only if the segment is wide
            }
        )
        cumulative += share
    return out


def _nice_max(value: Decimal) -> Decimal:
    if value <= 0:
        return Decimal(1)
    exp = Decimal(10) ** (len(str(int(value))) - 1)
    for step in ("1", "2", "2.5", "5", "10"):
        top = exp * Decimal(step)
        if top >= value:
            return top
    return exp * 10


def _y(value: Decimal, lo: Decimal, hi: Decimal) -> float:
    return round(TOP + float((hi - value) / (hi - lo)) * (H - TOP - BOTTOM), 1)


def _ticks(lo: Decimal, hi: Decimal) -> list[dict[str, Any]]:
    values = [hi, hi / 2, Decimal(0)] if lo == 0 else [hi, Decimal(0), lo]
    return [{"y": _y(v, lo, hi), "text": ("-" if v < 0 else "") + compact(v)} for v in values]


# (css class, id suffix, viewBox width). Each is shown only while the chart box is at least as
# wide as its viewBox (CSS container queries in app.css), so the drawing is never scaled below
# 1:1 and its 12 px text is never rendered smaller than 12 px, at any screen width.
VARIANTS = (("xs", "-xs", 240), ("s", "-s", 360), ("m", "-m", 520), ("wide", "", W))


def _frame(width: int) -> tuple[int, int]:
    """(width, left padding) of the viewBox."""
    return width, (LEFT if width >= 600 else 52 if width >= 500 else 44 if width >= 340 else 40)


def _show_month(i: int, slot: float) -> bool:
    return slot >= 30 or i % 2 == 0  # crowded phone axes label every second month


def earn_spend_chart(months: list[TrendMonth], width: int = W) -> dict[str, Any]:
    """Grouped bars: earnings (solid) and spending (hatched) per month, zero-based axis."""
    peak = max((max(m.totals.earnings, m.totals.spending) for m in months), default=Decimal(0))
    hi = _nice_max(peak)
    w, left = _frame(width)
    slot = (w - left - RIGHT) / len(months)
    bar = min(slot * 0.36, 26)
    base = _y(Decimal(0), Decimal(0), hi)
    bars = []
    for i, m in enumerate(months):
        cx = left + slot * (i + 0.5)
        item: dict[str, Any] = {
            "cx": round(cx, 1),
            "m": m,
            "has": m.totals.count > 0,
            "show_mo": _show_month(i, slot),
        }
        if item["has"]:
            for key, val, x in (
                ("earn", m.totals.earnings, cx - bar - 1),
                ("spend", m.totals.spending, cx + 1),
            ):
                top = _y(val, Decimal(0), hi)
                item[key] = {
                    "x": round(x, 1),
                    "y": top,
                    "w": round(bar, 1),
                    "h": round(base - top, 1),
                }
        bars.append(item)
    return {
        "w": w, "h": H, "base": base, "left": left, "right": w - RIGHT, "bars": bars,
        "ticks": _ticks(Decimal(0), hi), "label_y": H - 10,
    }  # fmt: skip


def net_chart(months: list[TrendMonth], width: int = W) -> dict[str, Any]:
    """Net savings per month as bars from a zero line: surplus up, deficit down (hatched)."""
    nets = [m.totals.net_savings for m in months if m.totals.count]
    hi = _nice_max(max([Decimal(0), *nets]))
    low = min([Decimal(0), *nets])
    lo = -_nice_max(-low) if low < 0 else Decimal(0)
    w, left = _frame(width)
    slot = (w - left - RIGHT) / len(months)
    bar = min(slot * 0.5, 36)
    zero = _y(Decimal(0), lo, hi)
    bars = []
    for i, m in enumerate(months):
        cx = left + slot * (i + 0.5)
        item: dict[str, Any] = {
            "cx": round(cx, 1),
            "m": m,
            "has": m.totals.count > 0,
            "show_mo": _show_month(i, slot),
            "show_val": slot >= 44,  # value labels only where they fit at 12 px; table has all
        }
        if item["has"]:
            net = m.totals.net_savings
            top = _y(net, lo, hi)
            item.update(
                x=round(cx - bar / 2, 1),
                y=min(top, zero),
                w=round(bar, 1),
                h=round(max(abs(top - zero), 1), 1),
                deficit=net < 0,
                label_y=round(top - 6, 1) if net >= 0 else round(top + 14, 1),
                label=("-" if net < 0 else "") + compact(net),
            )
        bars.append(item)
    return {
        "w": w, "h": H, "zero": zero, "left": left, "right": w - RIGHT, "bars": bars,
        "ticks": _ticks(lo, hi), "label_y": H - 10,
    }  # fmt: skip
