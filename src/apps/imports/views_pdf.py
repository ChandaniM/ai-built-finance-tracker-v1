"""PDF statement message page (T-038). OWNER: Track B.

The upload view (views.py, frozen) redirects a rejected .pdf upload here once READY is True.
Nothing is stored for a PDF: safety checks reject it before staging."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.core.guards import consent_required

from . import pdf_message as text

READY = True  # T-038 built: rejected .pdf uploads are sent to this page


@consent_required
@require_GET
def pdf_message(request: HttpRequest) -> HttpResponse:  # name fixed by the frozen urls.py
    return render(
        request,
        "imports/pdf_message.html",
        {"active": "imports", "title": text.TITLE, "message": text.MESSAGE},
    )
