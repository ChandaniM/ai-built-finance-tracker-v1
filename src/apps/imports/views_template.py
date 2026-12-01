"""CSV template page and download (T-037). OWNER: Track B."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.core.guards import consent_required

from . import template_view


@consent_required
@require_GET
def template_page(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "imports/template.html",
        {
            "active": "imports",
            "columns": template_view.COLUMN_HELP,
            "rules": template_view.RULES,
            "filename": template_view.FILENAME,
        },
    )


@consent_required
@require_GET
def template_download(request: HttpRequest) -> HttpResponse:
    response = HttpResponse(template_view.template_csv(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{template_view.FILENAME}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response
