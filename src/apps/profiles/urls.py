from django.urls import path

from . import views

app_name = "profiles"
urlpatterns = [
    path("consent/", views.consent, name="consent"),
    path("consent/declined/", views.declined, name="declined"),
    path("onboarding/step-1/", views.step1, name="step1"),
    path("account/details/edit/", views.edit, name="edit"),
    path("onboarding/step-2/", views.step2, name="step2"),
]
