from django.http import HttpRequest, HttpResponseRedirect
from django.templatetags.static import static
from django.urls import path

from . import views


def favicon(request: HttpRequest) -> HttpResponseRedirect:
    """Browsers ask for /favicon.ico on first load; send them to the SVG mark (same origin)."""
    return HttpResponseRedirect(static("img/favicon.svg"))


urlpatterns = [
    path("favicon.ico", favicon, name="favicon"),
    path("", views.home, name="home"),
    path("healthz/", views.health, name="health"),
    # /expenses/ is served by apps.ledger and /imports/ by apps.imports (T-115 seam).
    path("investments/", views.make_section("investments"), name="investments"),
    path("account/", views.make_section("account"), name="account"),
]
