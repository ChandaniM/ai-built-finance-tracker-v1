"""P/L display filters (T-051): sign, INR (Indian grouping), %, and a word so colour is never the
only signal. A missing % (invested 0) shows "n/a"."""

from decimal import Decimal

from django import template

from apps.core.templatetags.inr import format_inr

register = template.Library()

# Visible word and glyph per PL.direction. The glyph is decoration (aria-hidden in the template).
WORDS = {"Profit": ("Profit", "▲", "gain"), "Loss": ("Loss", "▼", "loss")}
FLAT = ("No change", "▬", "flat")


def format_inr2(value: Decimal) -> str:
    """Dashboard money rule (decisions.md, S5-4): Indian grouping, ALWAYS 2 decimals."""
    text = format_inr(value)
    return text if "." in text else f"{text}.00"


@register.filter
def inr2(value: Decimal | None) -> str:
    return "" if value in (None, "") else format_inr2(Decimal(value))


@register.filter
def signed_inr(value: Decimal) -> str:
    value = Decimal(value)
    text = format_inr2(value)
    return f"+{text}" if value > 0 else text


@register.filter
def signed_pct(value: Decimal | None) -> str:
    if value is None:
        return "n/a"
    return f"+{value:.2f}%" if value > 0 else f"{value:.2f}%"


@register.filter
def pl_word(direction: str) -> str:
    return WORDS.get(direction, FLAT)[0]


@register.filter
def pl_glyph(direction: str) -> str:
    return WORDS.get(direction, FLAT)[1]


@register.filter
def pl_class(direction: str) -> str:
    return WORDS.get(direction, FLAT)[2]
