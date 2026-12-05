from django.urls import path

from . import views

app_name = "ledger"
urlpatterns = [
    path("expenses/", views.index, name="index"),
    path("expenses/<str:pk>/edit/", views.edit, name="edit"),
    path("expenses/<str:pk>/delete/", views.delete, name="delete"),
    path("expenses/<str:pk>/category/", views.recategorise, name="recategorise"),
    path("categories/", views.categories, name="categories"),
    path("categories/<str:pk>/rename/", views.category_rename, name="category_rename"),
    path("categories/<str:pk>/delete/", views.category_delete, name="category_delete"),
]
