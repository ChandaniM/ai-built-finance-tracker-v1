from django.urls import path

from . import views

app_name = "privacy"
urlpatterns = [
    path("account/", views.account, name="account"),
    path("account/slip/<uuid:doc_id>/delete/", views.delete_slip, name="delete_slip"),
]
