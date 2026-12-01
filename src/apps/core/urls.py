from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("healthz/", views.health, name="health"),
    # /expenses/ is served by apps.ledger and /imports/ by apps.imports (T-115 seam).
    path("investments/", views.make_section("investments"), name="investments"),
    path("account/", views.make_section("account"), name="account"),
]
