from django.urls import path

from . import views

app_name = "documents"
urlpatterns = [
    path("documents/<uuid:doc_id>/", views.download, name="download"),
]
