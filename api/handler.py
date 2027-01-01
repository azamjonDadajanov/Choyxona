"""Vercel serverless entry point for the Choyxona Django API (WSGI)."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "choyxona" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings.production")
os.environ.setdefault("DJANGO_DEBUG", "False")

from core.wsgi import application  # noqa: E402

app = application
