"""Reject oversized upload requests by Content-Length BEFORE Django reads or spools the body.

Must sit above CsrfViewMiddleware: CSRF reads request.POST, which would parse the multipart body
into a temp file first. Only POSTs to the upload paths are checked (import page, slip step).
"""

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.template.loader import render_to_string


def too_large_response() -> HttpResponse:
    html = render_to_string("413.html", {"max_mb": settings.MAX_UPLOAD_BYTES // (1024 * 1024)})
    return HttpResponse(html, status=413)


class UploadSizeLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.method == "POST" and request.path in settings.UPLOAD_LIMITED_PATHS:
            limit = settings.MAX_UPLOAD_BYTES + settings.UPLOAD_FORM_OVERHEAD_BYTES
            try:
                length = int(request.META.get("CONTENT_LENGTH") or 0)
            except ValueError:
                length = 0
            if length > limit:
                return too_large_response()
        return self.get_response(request)
