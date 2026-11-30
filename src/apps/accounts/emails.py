from django.conf import settings
from django.core.mail import send_mail
from django.http import HttpRequest
from django.urls import reverse

from .models import EmailVerificationToken, User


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
