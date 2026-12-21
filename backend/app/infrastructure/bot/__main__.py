import asyncio
import logging

from aiogram import Bot, Dispatcher

from app.core.config import Settings
from app.core.container import Container
from app.domain.services.bot_texts import BOT_DESCRIPTION, BOT_SHORT_DESCRIPTION
from app.infrastructure.bot.handlers import build_router
from app.infrastructure.bot.reminder_worker import run_reminder_worker
from app.infrastructure.bot.rest_worker import run_rest_worker
from app.infrastructure.bot.webapp import WebAppAddress, run_tunnel_watcher


async def set_profile_texts(bot: Bot) -> None:
    """The text of the empty chat and the line in the bot's profile, for each language.

    Russian is also the text for everyone whose Telegram language is not listed.
    """
    try:
        for language in ("ru", "en"):
            code = None if language == "ru" else language
            await bot.set_my_description(BOT_DESCRIPTION[language], language_code=code)
            await bot.set_my_short_description(BOT_SHORT_DESCRIPTION[language], language_code=code)
    except Exception:  # a failed profile text must not stop the bot
        logging.getLogger(__name__).warning("could not set the bot description", exc_info=True)


async def main() -> None:
    settings = Settings()
    container = Container(settings)
    address = WebAppAddress(settings.webapp_url if not settings.tunnel_metrics_url else "")
    dispatcher = Dispatcher()
    router = build_router(
        container,
        settings.allowed_telegram_ids,
        address,
        settings.admin_telegram_ids,
        settings.approver_username,
        settings.access_retry_days,
    )
    dispatcher.include_router(router)
    async with Bot(settings.bot_token.get_secret_value()) as bot:
        await address.show_in_menu(bot)
        await set_profile_texts(bot)
        tasks = [
            asyncio.create_task(run_rest_worker(container)),
            asyncio.create_task(run_reminder_worker(container, address)),
        ]
        if settings.tunnel_metrics_url:
            watcher = run_tunnel_watcher(address, bot, settings.tunnel_metrics_url)
            tasks.append(asyncio.create_task(watcher))
        try:
            await dispatcher.start_polling(bot)
        finally:
            for task in tasks:
                task.cancel()
            await container.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
