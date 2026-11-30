from django.urls import path

from . import views

app_name = "profiles"
urlpatterns = [
    path("consent/", views.consent, name="consent"),
    path("consent/declined/", views.declined, name="declined"),
]
