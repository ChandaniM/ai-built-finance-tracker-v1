from django.urls import path

from . import views

app_name = "ledger"
urlpatterns = [
    path("expenses/", views.index, name="index"),
    path("expenses/<str:pk>/edit/", views.edit, name="edit"),
    path("expenses/<str:pk>/delete/", views.delete, name="delete"),
]
