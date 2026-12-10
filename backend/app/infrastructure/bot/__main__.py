import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import MenuButtonWebApp, WebAppInfo

from app.core.config import Settings
from app.core.container import Container
from app.infrastructure.bot.handlers import build_router
from app.infrastructure.bot.messenger import TelegramMessenger
from app.infrastructure.bot.rest_worker import run_rest_worker


async def main() -> None:
    settings = Settings()
    container = Container(settings)
    dispatcher = Dispatcher()
    dispatcher.include_router(
        build_router(container, settings.allowed_telegram_ids, settings.webapp_url)
    )
    async with Bot(settings.bot_token.get_secret_value()) as bot:
        if settings.webapp_url:
            web_app = WebAppInfo(url=settings.webapp_url)
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="Trainy", web_app=web_app)
            )
        worker = asyncio.create_task(run_rest_worker(container, TelegramMessenger(bot)))
        try:
            await dispatcher.start_polling(bot)
        finally:
            worker.cancel()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
