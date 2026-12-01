"""Root URL configuration. App URLs are added by later tasks."""

from django.urls import URLPattern, URLResolver, include, path

urlpatterns: list[URLPattern | URLResolver] = [
    path("accounts/", include("apps.accounts.urls")),
    path("", include("apps.profiles.urls")),
    path("", include("apps.documents.urls")),
    path("", include("apps.ledger.urls")),  # Track A (T-115 seam); before core
    path("", include("apps.imports.urls")),  # Track B (T-115 seam); before core
    path("", include("apps.core.urls")),
]
