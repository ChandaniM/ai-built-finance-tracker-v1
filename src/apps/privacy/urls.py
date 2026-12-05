from django.urls import path

from . import support, views

app_name = "privacy"
urlpatterns = [
    path("account/", views.account, name="account"),
    path("support/users/<int:user_id>/", support.support_user_view, name="support_user"),
    path("account/export/", views.export_data, name="export"),
    path("account/delete-all/", views.delete_all, name="delete_all"),
    path("account/deleted/", views.deleted, name="deleted"),
    path("account/slip/<uuid:doc_id>/delete/", views.delete_slip, name="delete_slip"),
]
