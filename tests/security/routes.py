"""Route inventory read from the URLconf, so a new route is covered by the security tests
automatically (T-060). A route with a URL parameter this module does not know FAILS the tests
until someone classifies it, so nothing slips through unreviewed."""

import re
from collections.abc import Iterator

from django.urls import URLPattern, URLResolver, get_resolver

_PARAM = re.compile(r"<(?:(?P<conv>\w+):)?(?P<name>\w+)>")

# URL parameters that name a user-owned object (A's id is substituted; B must get 404).
OWNED_PARAMS = {"batch_id", "doc_id", "holding_id", "match_id", "pk", "user_id"}
# URL parameters that are not user-owned objects, with a harmless stand-in value.
NEUTRAL_PARAMS = {"token": "not-a-real-token", "kind": "bank"}


def all_routes(patterns=None, prefix="") -> Iterator[str]:
    for p in patterns if patterns is not None else get_resolver().url_patterns:
        if isinstance(p, URLResolver):
            yield from all_routes(p.url_patterns, prefix + str(p.pattern))
        elif isinstance(p, URLPattern):
            yield prefix + str(p.pattern)


def params_of(route: str) -> list[str]:
    return [m.group("name") for m in _PARAM.finditer(route)]


def unclassified(route: str) -> list[str]:
    return [p for p in params_of(route) if p not in OWNED_PARAMS and p not in NEUTRAL_PARAMS]


def fill(route: str, values: dict[str, str]) -> str:
    """Return the concrete URL path for `route` using `values` (name -> value)."""
    return "/" + _PARAM.sub(lambda m: values[m.group("name")], route)


def owned_routes() -> list[str]:
    return [r for r in all_routes() if set(params_of(r)) & OWNED_PARAMS]
