"""Preview view. OWNER: Track A (T-036). Seam stub from T-116: returns 501."""

from django.http import HttpRequest, HttpResponse

from apps.core.guards import consent_required


@consent_required
def preview(request: HttpRequest, batch_id) -> HttpResponse:
    return HttpResponse("Preview is not built yet (T-036).", status=501)
