"""Authenticated download of a stored file, scoped to its owner (arch s.5, s.6)."""

from django.http import FileResponse, Http404, HttpRequest

from apps.core.guards import consent_required
from apps.core.scoped import get_for_user_or_404

from .models import Document
from .services import slip_path


@consent_required
def download(request: HttpRequest, doc_id):
    doc = get_for_user_or_404(Document, request.user, id=doc_id, deleted_at__isnull=True)
    path = slip_path(doc.storage_key)
    if not path.is_file():
        raise Http404
    name = f"salary-slip{path.suffix}"
    response = FileResponse(path.open("rb"), as_attachment=True, filename=name)
    response["Content-Type"] = doc.mime
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
