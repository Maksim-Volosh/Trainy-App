from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

GREETING = "Trainy записывает тренировки и подсказывает, что делать дальше."
OPEN_BUTTON = "Открыть Trainy"
COMING_SOON = "Trainy скоро откроется."
NOT_CONFIGURED = "Адрес приложения ещё не настроен."


def build_router(allowed_telegram_ids: frozenset[int], webapp_url: str) -> Router:
    router = Router()

    @router.message(CommandStart())
    async def start(message: Message) -> None:
        if message.from_user is None or message.from_user.id not in allowed_telegram_ids:
            await message.answer(COMING_SOON)
            return
        if not webapp_url:
            await message.answer(NOT_CONFIGURED)
            return
        button = InlineKeyboardButton(text=OPEN_BUTTON, web_app=WebAppInfo(url=webapp_url))
        await message.answer(
            GREETING, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[button]])
        )

    return router
