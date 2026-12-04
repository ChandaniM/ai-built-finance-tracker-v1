from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth.views import LoginView, LogoutView
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .emails import send_account_exists_email, send_password_reset_email, send_verification_email
from .forms import LoginForm, ResetConfirmForm, ResetRequestForm, SignupForm
from .middleware import seconds_left
from .models import EmailVerificationToken, PasswordResetToken
from .throttle import login_ip_limited, signup_limited_and_record


def signup(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("/")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        if signup_limited_and_record(request, email):
            return render(
                request,
                "accounts/signup.html",
                {
                    "form": form,
                    "limit_message": "Too many sign-up attempts. Wait an hour and try again.",
                },
                status=429,
            )
        # T-108: new and registered emails get the same redirect and page, and no sign-in
        # happens here, so the response cannot reveal whether the email has an account.
        try:
            with transaction.atomic():
                if get_user_model().objects.filter(email__iexact=email).exists():
                    raise IntegrityError("registered")
                user = form.save()
        except IntegrityError:
            make_password(form.cleaned_data["password"])  # same hashing cost as a new account
            send_account_exists_email(request, email)
        else:
            send_verification_email(request, user)
        return redirect("accounts:check_email")
    return render(
        request, "accounts/signup.html", {"form": form}, status=400 if form.errors else 200
    )


def check_email(request: HttpRequest) -> HttpResponse:
    """The one neutral page after any sign-up (T-108)."""
    return render(request, "accounts/check_email.html")


class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        # T-109: per-IP limit across all emails (password spraying); same 429 as the pair lock.
        if login_ip_limited(request):
            return lockout_response(request, {})
        return super().post(request, *args, **kwargs)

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


# ---------------- T-017 password reset ----------------
RESET_CTX = {"minutes": settings.PASSWORD_RESET_MINUTES}


def reset_request(request: HttpRequest) -> HttpResponse:
    """Same page and same status whether or not the email has an account."""
    form = ResetRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = get_user_model().objects.normalize_email(form.cleaned_data["email"])
        user = get_user_model().objects.filter(email=email, is_active=True).first()
        if user is not None and not PasswordResetToken.recently_issued(user):
            send_password_reset_email(request, user)
        return render(
            request,
            "accounts/reset_sent.html",
            {"email": email, "minutes": settings.PASSWORD_RESET_MINUTES},
        )
    return render(
        request, "accounts/reset_request.html", {"form": form}, status=400 if form.errors else 200
    )


RESET_SESSION_KEY = "password_reset_token"
# Token-free URL segment, same idea as Django's own views. Not a secret.
RESET_SET_PASSWORD = "set-password"  # noqa: S105  # nosec B105  # pragma: allowlist secret


def reset_confirm(request: HttpRequest, token: str) -> HttpResponse:
    """Emailed link. The token is in the request path exactly once: a live token is moved into
    the session and the browser is redirected to a token-free URL (arch s.6: no secrets in logs)."""
    if token == RESET_SET_PASSWORD:
        raw = request.session.get(RESET_SESSION_KEY)
        live = PasswordResetToken.lookup(raw) if raw else None
        if live is None:
            request.session.pop(RESET_SESSION_KEY, None)
            return render(request, "accounts/reset_invalid.html", RESET_CTX, status=410)
        return _reset_form(request, raw, live)
    if PasswordResetToken.lookup(token) is None:
        return render(request, "accounts/reset_invalid.html", RESET_CTX, status=410)
    request.session[RESET_SESSION_KEY] = token
    return redirect("accounts:reset_confirm", token=RESET_SET_PASSWORD)


def _reset_form(request: HttpRequest, raw: str, live) -> HttpResponse:
    form = ResetConfirmForm(request.POST or None, user=live.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = PasswordResetToken.consume(raw)  # single use: a second request loses here
            if user is None:
                request.session.pop(RESET_SESSION_KEY, None)
                return render(request, "accounts/reset_invalid.html", RESET_CTX, status=410)
            user.set_password(form.cleaned_data["password"])
            user.save(update_fields=["password"])  # also ends every other session (auth hash)
        request.session.pop(RESET_SESSION_KEY, None)
        messages.success(request, "Password changed. Sign in with your new password.")
        return redirect("accounts:login")
    return render(
        request, "accounts/reset_confirm.html", {"form": form}, status=400 if form.errors else 200
    )


# ---------------- T-018 session timeout ----------------
def expired(request: HttpRequest) -> HttpResponse:
    return render(request, "accounts/expired.html")


def session_status(request: HttpRequest) -> JsonResponse:
    """Seconds left. Reading it does not count as activity (see middleware)."""
    if not request.user.is_authenticated:
        return JsonResponse({"expired": True}, status=401)
    return JsonResponse({"seconds_left": max(0, seconds_left(request) or 0)})


@require_POST
def session_keepalive(request: HttpRequest) -> JsonResponse:
    """The user pressed "Stay signed in". The middleware already refreshed the clock."""
    if not request.user.is_authenticated:
        return JsonResponse({"expired": True}, status=401)
    return JsonResponse({"seconds_left": seconds_left(request)})
