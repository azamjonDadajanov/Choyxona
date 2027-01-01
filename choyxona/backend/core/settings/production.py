import os
from pathlib import Path

from .base import *  # noqa: F401,F403

DEBUG = False

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", False)  # noqa: F405
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", False)  # noqa: F405
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

if SECRET_KEY == "dev-insecure-secret-key-change-me":  # noqa: F405
    raise RuntimeError("DJANGO_SECRET_KEY must be set in production")

# Vercel serverless runtime: read-only project filesystem, short-lived instances.
if os.environ.get("VERCEL"):
    ALLOWED_HOSTS = sorted(set(ALLOWED_HOSTS) | {".vercel.app"})  # noqa: F405
    CSRF_TRUSTED_ORIGINS = sorted(set(CSRF_TRUSTED_ORIGINS) | {"https://*.vercel.app"})  # noqa: F405
    DATABASES["default"]["CONN_MAX_AGE"] = 0  # noqa: F405
    # No collectstatic step on Vercel; plain storage avoids a missing manifest error.
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}  # noqa: F405
    # Writable temp space only. Uploads do not persist on serverless instances.
    MEDIA_ROOT = Path("/tmp/choyxona-media")  # noqa: F405
    STATIC_ROOT = Path("/tmp/choyxona-static")  # noqa: F405
