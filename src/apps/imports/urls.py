from django.urls import path

from . import (
    views,
    views_bank,
    views_holdings,
    views_mapping,
    views_pdf,
    views_preview,
    views_template,
)

app_name = "imports"
urlpatterns = [
    # Sprint 4 seam (T-116). Track A: mapping, preview. Track B: template, pdf, bank confirm.
    path("imports/<uuid:batch_id>/mapping/", views_mapping.mapping, name="mapping"),
    path("imports/<uuid:batch_id>/preview/", views_preview.preview, name="preview"),
    path("imports/<uuid:batch_id>/preview/tags/", views_preview.save_tags, name="preview_tags"),
    path(
        "imports/<uuid:batch_id>/holdings/",
        views_holdings.holdings_preview,
        name="holdings_preview",
    ),
    path(
        "imports/<uuid:batch_id>/holdings/confirm/",
        views_holdings.holdings_confirm,
        name="holdings_confirm",
    ),
    path(
        "imports/template-<str:kind>.csv",
        views_holdings.holdings_template,
        name="holdings_template",
    ),
    path("imports/template/", views_template.template_page, name="template"),
    path("imports/template.csv", views_template.template_download, name="template_download"),
    path("imports/pdf/", views_pdf.pdf_message, name="pdf"),
    path("imports/<uuid:batch_id>/bank-confirm/", views_bank.bank_confirm, name="bank_confirm"),
    path("imports/", views.index, name="index"),
    path("imports/<uuid:batch_id>/confirm/", views.confirm, name="confirm"),
    path("imports/<uuid:batch_id>/cancel/", views.cancel, name="cancel"),
]
