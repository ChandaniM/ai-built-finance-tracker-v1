"""CSV template page and download. OWNER: Track B (T-037). Seam stubs from T-116: return 501."""

from django.http import HttpRequest, HttpResponse

from apps.core.guards import consent_required


@consent_required
def template_page(request: HttpRequest) -> HttpResponse:
    return HttpResponse("The CSV template page is not built yet (T-037).", status=501)


@consent_required
def template_download(request: HttpRequest) -> HttpResponse:
    return HttpResponse("The CSV template download is not built yet (T-037).", status=501)
