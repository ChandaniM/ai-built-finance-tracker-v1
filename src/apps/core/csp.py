"""Strict Content-Security-Policy on every response (T-110, arch s.6 XSS row).

A small middleware instead of django-csp: one header, no extra dependency to pin or audit.

Scripts: 'self' only. No inline <script>, no on* handlers, no javascript: URLs, no eval. Every
script lives in src/static (a template test enforces it).
Styles: stylesheets 'self' only (no inline <style>). Inline style="" ATTRIBUTES are still allowed
through `style-src-attr 'unsafe-inline'`, a documented exception (docs/decisions.md 2026-12-02):
a few are computed per request (dashboard bar widths) and a nonce or hash cannot cover attributes
without 'unsafe-hashes'. A style attribute cannot run script.
Fonts, images, XHR: 'self' (fonts are self-hosted under static/fonts); images also allow data:.
"""

from __future__ import annotations

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

CSP_DIRECTIVES: dict[str, str] = {
    "default-src": "'self'",
    "script-src": "'self'",
    "style-src": "'self'",
    "style-src-attr": "'unsafe-inline'",
    "img-src": "'self' data:",
    "font-src": "'self'",
    "connect-src": "'self'",
    "object-src": "'none'",
    "base-uri": "'self'",
    "form-action": "'self'",
    "frame-ancestors": "'none'",
}


def build_policy() -> str:
    return "; ".join(f"{name} {value}" for name, value in CSP_DIRECTIVES.items())


POLICY = build_policy()


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        response.headers.setdefault("Content-Security-Policy", POLICY)
        return response
