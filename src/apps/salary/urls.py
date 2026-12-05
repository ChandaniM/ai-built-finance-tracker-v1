from django.urls import path

from . import views

app_name = "salary"
urlpatterns = [
    path("salary/", views.index, name="index"),
    path("salary/<uuid:match_id>/accept/", views.accept, name="accept"),
    path("salary/<uuid:match_id>/reject/", views.reject, name="reject"),
]
