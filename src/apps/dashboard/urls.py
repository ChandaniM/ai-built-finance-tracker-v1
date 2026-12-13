from django.urls import path

from . import views

app_name = "dashboard"
urlpatterns = [
    path("dashboard/", views.index, name="index"),
    path("dashboard/rows/", views.rows, name="rows"),
    # Listed before apps.core in config/urls.py, so this wins over the core placeholder.
    path("investments/", views.investments_page, name="investments"),
    path(
        "investments/<uuid:holding_id>/remove/",
        views.remove_holding,
        name="remove_holding",
    ),
]
