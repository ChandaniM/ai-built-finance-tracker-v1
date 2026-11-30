"""Access guard (T-020): data pages need login AND consent to the current notice."""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

from apps.profiles.models import has_consent


def consent_required(view):
    """Anonymous -> sign-in page (with ?next). Signed in without consent -> consent screen."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not has_consent(request.user):
            return redirect("profiles:consent")
        return view(request, *args, **kwargs)

    return wrapper
