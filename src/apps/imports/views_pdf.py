"""PDF statement message. OWNER: Track B (T-038). Seam stub from T-116: returns 501.

Track B: when the page works, set READY = True; the upload view then sends rejected .pdf
uploads here (no edit to views.py needed)."""

from django.http import HttpRequest, HttpResponse

from apps.core.guards import consent_required

READY = False  # STUB (T-116). Track B sets True when T-038 works.


@consent_required
def pdf_message(request: HttpRequest) -> HttpResponse:
    return HttpResponse("The PDF message page is not built yet (T-038).", status=501)
