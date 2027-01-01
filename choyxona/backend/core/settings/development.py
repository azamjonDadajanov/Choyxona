from .base import *  # noqa: F401,F403

DEBUG = env_bool("DJANGO_DEBUG", True)  # noqa: F405
ALLOWED_HOSTS = ["*"]

# Allow social/telegram login flows in development by default.
TELEGRAM_NOTIFICATIONS_ENABLED = env_bool("TELEGRAM_NOTIFICATIONS_ENABLED", False)

INTERNAL_IPS = ["127.0.0.1"]
