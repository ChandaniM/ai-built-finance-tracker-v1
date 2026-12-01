"""Bank import confirm. OWNER: Track B (T-039). Seam stub from T-116: returns 501.

Track B: the commit logic lives in bank_commit.py; this view calls it."""

from django.http import HttpRequest, HttpResponse
from django.views.decorators.http import require_POST

from apps.core.guards import consent_required


@consent_required
@require_POST
def bank_confirm(request: HttpRequest, batch_id) -> HttpResponse:
    return HttpResponse("Bank import confirm is not built yet (T-039).", status=501)
