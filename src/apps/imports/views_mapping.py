"""Column mapping view. OWNER: Track A (T-035). Seam stub from T-116: returns 501.

Track A: replace `mapping`'s body. When the screen works, set READY = True; the upload view in
views.py then redirects to this page after staging (no edit to views.py needed)."""

from django.http import HttpRequest, HttpResponse

from apps.core.guards import consent_required

READY = False  # STUB (T-116). Track A sets True when T-035 works.


@consent_required
def mapping(request: HttpRequest, batch_id) -> HttpResponse:
    return HttpResponse("Column mapping is not built yet (T-035).", status=501)
