"""Entry point for the Choyxona Telegram bot (Aiogram 3, long polling)."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher

from .api import BackendAPI
from .cart import CartStore
from .config import BotConfig
from .handlers import admin, common, menu, orders, reservations, reviews

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("choyxona.bot")


def build_dispatcher(api: BackendAPI, cart: CartStore | None = None) -> Dispatcher:
    dp = Dispatcher()
    dp["api"] = api
    dp["cart"] = cart or CartStore()
    # Admin and reviews first so their specific commands are matched before the generic ones.
    dp.include_router(common.router)
    dp.include_router(menu.router)
    dp.include_router(orders.router)
    dp.include_router(reservations.router)
    dp.include_router(reviews.router)
    dp.include_router(admin.router)
    return dp


async def run() -> None:
    config = BotConfig.from_env()
    api = BackendAPI(config.backend_api_url, config.api_key, timeout=config.request_timeout)
    bot = Bot(token=config.token)
    dp = build_dispatcher(api)
    logger.info("Starting Choyxona bot, backend=%s", config.backend_api_url)
    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=config.drop_pending_updates,
        )
    finally:
        await api.close()
        await bot.session.close()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
