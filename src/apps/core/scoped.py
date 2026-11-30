"""Scoped manager (arch s.4, s.7): every user-owned model queries through `for_user(user)`.

`Model.objects.all()`, `.filter()`, `.get()` and friends raise `UnscopedQueryError`, so a view
cannot forget the user filter by accident. `unscoped()` is the one explicit, greppable escape
hatch (admin tooling, delete-all verification, migrations).
"""

from __future__ import annotations

from typing import Any

from django.db import models
from django.http import Http404


class UnscopedQueryError(RuntimeError):
    """A user-owned model was queried without saying whose rows are wanted."""


class ScopedManager[M: models.Model](models.Manager[M]):
    def get_queryset(self) -> models.QuerySet[M]:
        raise UnscopedQueryError(
            f"{self.model.__name__}: use .objects.for_user(user) (or .unscoped() on purpose)."
        )

    def unscoped(self) -> models.QuerySet[M]:
        return super().get_queryset()

    def for_user(self, user: Any) -> models.QuerySet[M]:
        if user is None or getattr(user, "pk", None) is None:
            raise UnscopedQueryError("for_user() needs a saved user.")
        return self.unscoped().filter(user_id=user.pk)

    def create(self, **kwargs: Any) -> M:
        if kwargs.get("user") is None and kwargs.get("user_id") is None:
            raise UnscopedQueryError("create() needs user=...")
        return self.unscoped().create(**kwargs)


def get_for_user_or_404[M: models.Model](model: type[M], user: Any, **lookup: Any) -> M:
    """Fetch one row owned by `user`. Someone else's id gives 404, same as a missing id."""
    try:
        return model.objects.for_user(user).get(**lookup)  # type: ignore[attr-defined]
    except (model.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404 from exc
