"""Settings for automated tests.

Uses PostgreSQL when TEST_DB_ENGINE=postgres (default when available),
otherwise SQLite to allow tests in environments without a PostgreSQL server.
"""
import os

from .base import *  # noqa: F401,F403

TEST_DB_ENGINE = os.environ.get("TEST_DB_ENGINE", "sqlite").lower()

if TEST_DB_ENGINE == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "choyxona"),
            "USER": os.environ.get("POSTGRES_USER", "choyxona"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "choyxona"),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
TELEGRAM_NOTIFICATIONS_ENABLED = False
BOT_API_KEY = "test-bot-api-key"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {"anon": "10000/min", "user": "10000/min"}}  # noqa: F405
LOGGING["root"]["level"] = "ERROR"  # noqa: F405
