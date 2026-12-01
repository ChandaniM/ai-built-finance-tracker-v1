"""Ledger services (business logic; views stay thin)."""

from __future__ import annotations

from typing import Any

from django.db import transaction

from .models import DEFAULT_CATEGORIES, Category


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
