"""Root URL configuration. App URLs are added by later tasks."""

from django.urls import URLPattern, URLResolver, include, path

handler500 = "apps.core.views.server_error"

urlpatterns: list[URLPattern | URLResolver] = [
    path("accounts/", include("apps.accounts.urls")),
    path("", include("apps.profiles.urls")),
    path("", include("apps.documents.urls")),
    path("", include("apps.ledger.urls")),  # Track A (T-115 seam); before core
    path("", include("apps.imports.urls")),  # Track B (T-115 seam); before core
    path("", include("apps.dashboard.urls")),  # Sprint 5 (Dev C); "/" itself is core.home
    path("", include("apps.salary.urls")),  # Sprint 10 (T-119)
    path("", include("apps.privacy.urls")),  # Sprint 7 (Dev D); /account/ before core placeholder
    path("", include("apps.core.urls")),
]
