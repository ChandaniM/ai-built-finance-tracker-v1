"""Shared settings. Every secret or deployment value is read from the environment.

No default is given for SECRET_KEY here; each environment module decides its policy.
"""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # src/


def env(name: str, default: str | None = None) -> str:
    """Read an environment variable; raise if missing and no default is given."""
    value = os.environ.get(name, default)
    if value is None or value == "":
        raise ImproperlyConfigured(f"Missing required environment variable: {name}")
    return value


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


DEBUG = False
ALLOWED_HOSTS: list[str] = env_list("ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "axes",  # login throttling (T-016)
    "apps.core",
    "apps.accounts",
    "apps.profiles",
    "apps.documents",
    "apps.privacy",  # Sprint 7 privacy (Dev D)
    "apps.ledger",  # Track A (T-115 seam)
    "apps.imports",  # Track B (T-115 seam)
    "apps.dashboard",  # Sprint 5 dashboard (Dev C)
    "apps.investments",  # Sprint 6 holdings (Dev E)
    "apps.salary",  # Sprint 10 salary verification (T-119)
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "apps.core.csp.ContentSecurityPolicyMiddleware",  # strict CSP on every response (T-110)
    "whitenoise.middleware.WhiteNoiseMiddleware",  # serves static files under gunicorn
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "apps.core.middleware.UploadSizeLimitMiddleware",  # before CSRF, which reads the body
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.accounts.middleware.IdleTimeoutMiddleware",  # 30-min inactivity (T-018)
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",  # must be last
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.accounts.context.session_settings",
            ],
        },
    },
]

# Database: PostgreSQL is the target (arch s.3). Dev may fall back to sqlite so unit tests run
# without a server; staging and prod override DATABASES via postgres_from_env() (DB_* required).
DATABASES = {
    "default": {
        "ENGINE": os.environ.get("DB_ENGINE", "django.db.backends.sqlite3"),
        "NAME": os.environ.get("DB_NAME", str(BASE_DIR / "db.sqlite3")),
        "USER": os.environ.get("DB_USER", ""),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", ""),
        "PORT": os.environ.get("DB_PORT", ""),
    }
}


def postgres_from_env() -> dict[str, str]:
    """PostgreSQL config where every DB_* variable is mandatory (no defaults)."""
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME"),
        "USER": env("DB_USER"),
        "PASSWORD": env("DB_PASSWORD"),
        "HOST": env("DB_HOST"),
        "PORT": env("DB_PORT"),
    }


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"  # S5-5: greeting and dd/mm/yyyy dates in IST; storage stays UTC (USE_TZ)
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"  # filled by `collectstatic` at image build time
# Compressed (gzip/brotli) but un-hashed by default so dev/tests need no collectstatic.
# prod/staging switch to the manifest (hashed, cache-forever) variant.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

# Private uploads (salary slips). NOT under STATIC_ROOT / STATICFILES_DIRS and no MEDIA_URL is
# routed: files leave only through the authenticated download view (arch s.5). In Docker this
# is the `media` volume; locally it is the git-ignored <repo>/media/.
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT") or (BASE_DIR.parent / "media"))
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # FR-4 / FR-24: 10 MB
# Request-size bounds (decisions.md 2026-12-01). The middleware rejects an upload POST whose
# Content-Length exceeds MAX_UPLOAD_BYTES + form overhead with a 413, before the body is read.
UPLOAD_FORM_OVERHEAD_BYTES = 512 * 1024
UPLOAD_LIMITED_PATHS = ("/imports/", "/onboarding/step-1/")
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024  # non-file form data: 1 MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024  # larger files spool to a temp file, not RAM

EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "1025"))
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "noreply@finance-tracker.local")

X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 30 * 60  # backstop; the real idle check is IdleTimeoutMiddleware
SESSION_SAVE_EVERY_REQUEST = False  # the idle middleware writes the session on every normal request
SESSION_IDLE_TIMEOUT_SECONDS = 30 * 60  # FR-20 / AQ-10
SESSION_WARNING_SECONDS = 5 * 60  # warn this long before sign-out (not in the prototype)

# --- Authentication (T-013, T-016; arch s.6) ---
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "accounts:login"

# Argon2 first (argon2-cffi); PBKDF2 stays so any older hashes still verify and get upgraded.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # must be first
    "django.contrib.auth.backends.ModelBackend",
]
# django-axes: 5 failed logins for the same email + IP lock that pair for 15 minutes.
AXES_FAILURE_LIMIT = int(os.environ.get("AXES_FAILURE_LIMIT", "5"))
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = [["ip_address", "username"]]
AXES_USERNAME_CALLABLE = "apps.accounts.views.axes_username"
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_CALLABLE = "apps.accounts.views.lockout_response"
AXES_ENABLE_ACCESS_FAILURE_LOG = False
AXES_CLIENT_IP_CALLABLE = "apps.accounts.throttle.trusted_client_ip"
# Number of reverse proxies WE run in front of the app (0 = none: use REMOTE_ADDR only).
TRUSTED_PROXY_COUNT = int(os.environ.get("TRUSTED_PROXY_COUNT", "0"))
# T-109: failed logins from one IP summed over ALL emails inside the 15-minute window.
LOGIN_IP_FAILURE_LIMIT = int(os.environ.get("LOGIN_IP_FAILURE_LIMIT", "20"))
# T-108: sign-up submissions per hour (refused attempts are not counted).
SIGNUP_IP_LIMIT_PER_HOUR = int(os.environ.get("SIGNUP_IP_LIMIT_PER_HOUR", "5"))
SIGNUP_EMAIL_LIMIT_PER_HOUR = int(os.environ.get("SIGNUP_EMAIL_LIMIT_PER_HOUR", "3"))

# Email verification link lifetime (T-015).
EMAIL_VERIFY_HOURS = 24
EMAIL_VERIFY_RESEND_SECONDS = 60
CSRF_COOKIE_SAMESITE = "Lax"

# Password reset link lifetime, minutes (prototype copy says 30) (T-017).
PASSWORD_RESET_MINUTES = 30
PASSWORD_RESET_RESEND_SECONDS = 60

# Disclosed in the privacy notice (AQ-6, arch s.6). Change the notice version if this changes.
BACKUP_RETENTION_DAYS = 14

# --- Import limits (T-115 seam; used by Track B, T-032 onward) ---
IMPORTS = {
    "MAX_FILE_BYTES": 10 * 1024 * 1024,  # FR-24: 10 MB
    "MAX_ROWS": 20_000,  # FR-24: 20,000 rows
}

# --- Logging (T-017, arch s.6): token paths are redacted before any handler writes them ---
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "redact_tokens": {"()": "apps.core.logfilters.RedactTokensFilter"},
        # T-031: redacts amounts, notes and other sensitive values from log records
        # (implemented in apps/core/logfilters.py).
        "redact_sensitive": {"()": "apps.core.logfilters.RedactSensitiveFilter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["redact_tokens", "redact_sensitive"],
        },
    },
    # Handler-level filter covers django.request, django.server and anything else that propagates.
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django": {"handlers": [], "level": "INFO", "propagate": True},
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
