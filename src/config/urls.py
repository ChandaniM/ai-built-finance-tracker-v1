"""Root URL configuration. App URLs are added by later tasks."""

from django.urls import URLPattern, URLResolver, include, path

urlpatterns: list[URLPattern | URLResolver] = [
    path("accounts/", include("apps.accounts.urls")),
    path("", include("apps.profiles.urls")),
    path("", include("apps.documents.urls")),
    path("", include("apps.core.urls")),
]
