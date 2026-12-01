from django.urls import path

from . import views

app_name = "imports"
urlpatterns = [
    path("imports/", views.index, name="index"),
    path("imports/<uuid:batch_id>/confirm/", views.confirm, name="confirm"),
    path("imports/<uuid:batch_id>/cancel/", views.cancel, name="cancel"),
]
