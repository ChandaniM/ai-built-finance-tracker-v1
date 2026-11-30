"""Root URL configuration. App URLs are added by later tasks."""

from django.urls import URLPattern, URLResolver, include, path

urlpatterns: list[URLPattern | URLResolver] = [path("", include("apps.core.urls"))]
