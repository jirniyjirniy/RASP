"""
Django settings for the RASP educational security lab.

This is an INTENTIONALLY VULNERABLE training stand. Do not deploy it on a
public network. See README.md for details.
"""

import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default):
    """Read a boolean flag from the environment ('1', 'true', 'yes', 'on')."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


# ---------------------------------------------------------------------------
# EDUCATIONAL LAB SWITCH
# ---------------------------------------------------------------------------
# FIXED branch: both vulnerabilities are remediated unconditionally (the chat
# inbox escapes message bodies; uploads are validated against an image
# allow-list). This flag now only drives a cosmetic UI tag and defaults to off;
# it no longer re-enables the vulnerabilities.
VULNERABLE = env_bool("VULNERABLE", False)


# Quick-start development settings - unsuitable for production.

SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "django-insecure-j#-knqu3w(*8h27xs3ycmqz-esf_mo34+nop@ysfp_@*7kld4d",
)

# Secure by default: DEBUG off unless explicitly enabled.
DEBUG = env_bool("DEBUG", False)

# Explicit host allow-list (no wildcard). Override via ALLOWED_HOSTS env.
ALLOWED_HOSTS = os.environ.get(
    "ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0,web,testserver"
).split(",")
CSRF_TRUSTED_ORIGINS = ["http://localhost:8000", "http://127.0.0.1:8000"]


# Application definition

INSTALLED_APPS = [
    # Channels' ASGI server. Must come before staticfiles so its runserver
    # command takes precedence.
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "channels",
    "rest_framework",
    "corsheaders",
    # Lab apps
    "shop",
    "chat",
    "uploads",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Adds Content-Security-Policy and related response headers (defence in
    # depth against XSS / data exfiltration).
    "config.security.SecurityHeadersMiddleware",
    # WhiteNoise serves the built React bundle (and Django admin assets) in
    # production, right after SecurityMiddleware.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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
            ],
        },
    },
]

# Both WSGI (admin/HTTP) and ASGI (Channels/WebSocket) entrypoints exist.
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Single-process in-memory channel layer (no Redis needed for this lab).
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    }
}


# Database
# Uses PostgreSQL when POSTGRES_* env vars are present (docker-compose),
# otherwise falls back to local SQLite (handy for tests / CI).
if os.environ.get("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["POSTGRES_DB"],
            "USER": os.environ.get("POSTGRES_USER", "postgres"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
            "HOST": os.environ.get("POSTGRES_HOST", "db"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Internationalization

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# Static & media files

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# The built React SPA (frontend/dist) is copied here in the Docker build and
# collected into STATIC_ROOT. When present, it is served as static files and
# its index.html backs the SPA catch-all route (see config/urls.py).
FRONTEND_DIST = BASE_DIR / "frontend_dist"
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.exists() else []

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Django REST Framework — session auth (matches the admin login choice).
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
}

# CORS / CSRF for the Vite dev server (frontend on :5173 talking to API on :8000).
# In docker the built SPA is served same-origin, so this only matters in dev.
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS += [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


# ---------------------------------------------------------------------------
# Security hardening (defence in depth)
# ---------------------------------------------------------------------------
# Response headers
SECURE_CONTENT_TYPE_NOSNIFF = True          # X-Content-Type-Options: nosniff
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"                     # clickjacking

# Cookies
SESSION_COOKIE_HTTPONLY = True              # session cookie not readable from JS
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# CSRF cookie stays readable (the SPA echoes it back in the X-CSRFToken header).
CSRF_COOKIE_HTTPONLY = False

# HTTPS-only knobs — enable behind TLS with SECURE_SSL=1.
_ssl = env_bool("SECURE_SSL", False)
SECURE_SSL_REDIRECT = _ssl
SESSION_COOKIE_SECURE = _ssl
CSRF_COOKIE_SECURE = _ssl
if _ssl:
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Upload limits (also enforced in uploads/services.py)
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", 5 * 1024 * 1024))
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_BYTES