from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .emails import send_verification_email
from .forms import LoginForm, SignupForm
from .models import EmailVerificationToken


def signup(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("/")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        send_verification_email(request, user)
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request, "Account created. We sent a link to your email; open it to confirm."
        )
        return redirect("/")  # consent screen (T-019) will become the next step
    return render(
        request, "accounts/signup.html", {"form": form}, status=400 if form.errors else 200
    )


class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form), status=400)


class SignOutView(LogoutView):
    """POST only (Django 5)."""


def lockout_response(request: HttpRequest, credentials: dict, *args, **kwargs) -> HttpResponse:
    """Shown when axes locks a (email, IP) pair. Same text whether or not the account exists."""
    minutes = int(settings.AXES_COOLOFF_TIME.total_seconds() // 60)
    context = {
        "form": LoginForm(request),
        "lockout_message": f"Too many sign-in attempts. Wait {minutes} minutes and try again.",
    }
    return render(request, "accounts/login.html", context, status=429)


def axes_username(request: HttpRequest, credentials: dict | None = None) -> str:
    """Throttle key: email lower-cased so changing the case cannot dodge the counter."""
    raw = (credentials or {}).get("username") or request.POST.get("username", "")
    return str(raw).strip().lower()


def verify(request: HttpRequest, token: str) -> HttpResponse:
    user = EmailVerificationToken.consume(token)
    ok = user is not None
    return render(request, "accounts/verify_result.html", {"ok": ok}, status=200 if ok else 410)


@login_required
@require_POST
def resend_verification(request: HttpRequest) -> HttpResponse:
    user = request.user
    if user.is_email_verified:
        messages.info(request, "Your email is already confirmed.")
        return redirect("/")
    recent = EmailVerificationToken.objects.filter(
        user=user,
        created_at__gt=timezone.now() - timedelta(seconds=settings.EMAIL_VERIFY_RESEND_SECONDS),
    ).exists()
    if recent:
        messages.warning(
            request, "A link was sent a moment ago. Wait a minute before asking again."
        )
    else:
        send_verification_email(request, user)
        messages.success(request, "We sent a new link. Older links no longer work.")
    return redirect("/")
