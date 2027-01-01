"""Bot configuration loaded from environment variables."""
import os
from dataclasses import dataclass
from pathlib import Path

try:  # pragma: no cover - optional convenience for local runs
    from dotenv import load_dotenv

    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    load_dotenv(PROJECT_ROOT / ".env")
    load_dotenv()
except Exception:  # pragma: no cover
    pass


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class BotConfig:
    token: str
    api_key: str
    backend_api_url: str = "http://127.0.0.1:8000/api/bot"
    request_timeout: float = 15.0
    drop_pending_updates: bool = False

    @classmethod
    def from_env(cls) -> "BotConfig":
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        api_key = os.environ.get("BOT_API_KEY", "").strip()
        if not token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not set. Add it to the environment or .env file.")
        if not api_key:
            raise RuntimeError("BOT_API_KEY is not set. It must match the backend BOT_API_KEY.")
        return cls(
            token=token,
            api_key=api_key,
            backend_api_url=os.environ.get("BACKEND_API_URL", "http://127.0.0.1:8000/api/bot").rstrip("/"),
            request_timeout=float(os.environ.get("BOT_REQUEST_TIMEOUT", "15")),
            drop_pending_updates=_bool(os.environ.get("BOT_DROP_PENDING_UPDATES"), False),
        )
