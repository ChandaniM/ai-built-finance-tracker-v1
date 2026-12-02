"""Local development settings. SECRET_KEY has a dev-only placeholder default."""

import os

from .base import *  # noqa: F403

DEBUG = True
SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-only-insecure-placeholder-not-a-secret"  # noqa: S105
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", *ALLOWED_HOSTS]  # noqa: F405
# Local live tests and manual testing sign up many throwaway accounts from one IP, so the dev
# default for the sign-up IP limit is high. Staging and prod use the base default (5/hour).
SIGNUP_IP_LIMIT_PER_HOUR = int(os.environ.get("SIGNUP_IP_LIMIT_PER_HOUR", "200"))
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"  # mailpit (T-009)
