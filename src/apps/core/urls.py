from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("healthz/", views.health, name="health"),
    path("expenses/", views.make_section("expenses"), name="expenses"),
    path("investments/", views.make_section("investments"), name="investments"),
    path("imports/", views.make_section("imports"), name="imports"),
    path("account/", views.make_section("account"), name="account"),
]
