from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("signup/check-email/", views.check_email, name="check_email"),
    path("login/", views.SignInView.as_view(), name="login"),
    path("logout/", views.SignOutView.as_view(), name="logout"),
    path("reset/", views.reset_request, name="reset"),
    path("reset/<str:token>/", views.reset_confirm, name="reset_confirm"),
    path("expired/", views.expired, name="expired"),
    path("session/status/", views.session_status, name="session_status"),
    path("session/keepalive/", views.session_keepalive, name="session_keepalive"),
    path("verify/resend/", views.resend_verification, name="resend"),
    path("verify/<str:token>/", views.verify, name="verify"),
]
