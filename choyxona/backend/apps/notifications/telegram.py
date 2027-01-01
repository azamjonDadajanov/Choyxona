import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id, text, reply_markup=None, parse_mode=None):
    """Send a Telegram message through the Bot API. Returns True on success.

    Failures are logged and never break the calling business transaction.
    """
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not token or not chat_id:
        logger.info("Telegram message skipped: token or chat_id is missing.")
        return False
    payload = {"chat_id": chat_id, "text": text[:4096]}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    if parse_mode:
        payload["parse_mode"] = parse_mode
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage", json=payload, timeout=5
        )
        if response.status_code != 200:
            logger.warning("Telegram send failed: %s %s", response.status_code, response.text[:200])
            return False
        return True
    except requests.RequestException as exc:
        logger.warning("Telegram send error: %s", exc)
        return False
