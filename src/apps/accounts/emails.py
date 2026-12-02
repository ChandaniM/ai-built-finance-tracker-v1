from django.conf import settings
from django.core.mail import send_mail
from django.http import HttpRequest
from django.urls import reverse

from .models import EmailVerificationToken, PasswordResetToken, User


def send_verification_email(request: HttpRequest, user: User) -> None:
    raw = EmailVerificationToken.issue(user)
    link = request.build_absolute_uri(reverse("accounts:verify", args=[raw]))
    hours = settings.EMAIL_VERIFY_HOURS
    send_mail(
        subject="Confirm your email for Finance Tracker",
        message=(
            "Welcome to Finance Tracker.\n\n"
            f"Confirm your email by opening this link (works once, for {hours} hours):\n{link}\n\n"
            "If you did not create an account, ignore this email.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_account_exists_email(request: HttpRequest, email: str) -> None:
    """Sent instead of creating anything when someone signs up with a registered email (T-108)."""
    send_mail(
        subject="Someone tried to sign up with your email",
        message=(
            "Someone tried to create a Finance Tracker account with this email address, "
            "but you already have one. Nothing was changed.\n\n"
            f"Sign in: {request.build_absolute_uri(reverse('accounts:login'))}\n"
            f"Forgot your password: {request.build_absolute_uri(reverse('accounts:reset'))}\n\n"
            "If this was not you, you can ignore this email.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
    )


def send_password_reset_email(request: HttpRequest, user: User) -> None:
    raw = PasswordResetToken.issue(user)
    link = request.build_absolute_uri(reverse("accounts:reset_confirm", args=[raw]))
    minutes = settings.PASSWORD_RESET_MINUTES
    send_mail(
        subject="Reset your Finance Tracker password",
        message=(
            f"Open this link to choose a new password (works once, for {minutes} minutes):\n"
            f"{link}\n\n"
            "If you did not ask for this, ignore this email. Your password stays the same.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
