"""The single Indian-grouping filter (arch s.7): {{ value|inr }} -> ₹13,20,000 / ₹85,000.50."""

from decimal import Decimal

from django import template

register = template.Library()


def format_inr(value: Decimal | int | str) -> str:
    amount = Decimal(value).quantize(Decimal("0.01"))
    sign = "-" if amount < 0 else ""
    whole, _, frac = f"{abs(amount):f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join([*groups, tail])
    out = f"{sign}₹{whole}"
    return out if frac == "00" else f"{out}.{frac}"


@register.filter(name="inr")
def inr(value):
    if value in (None, ""):
        return ""
    return format_inr(value)
