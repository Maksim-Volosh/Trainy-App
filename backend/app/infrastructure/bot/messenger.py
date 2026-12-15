from aiogram import Bot
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.domain.interfaces.messenger import IMessenger

REST_OVER = "Отдых закончен, можешь продолжать"


class TelegramMessenger(IMessenger):
    def __init__(self, token: str) -> None:
        self._token = token
        self._client: Bot | None = None

    @property
    def _bot(self) -> Bot:
        # Created on first use: building it needs a running event loop.
        if self._client is None:
            self._client = Bot(self._token)
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.session.close()

    async def send_rest_over(self, telegram_id: int) -> int:
        return (await self._bot.send_message(telegram_id, REST_OVER)).message_id

    async def send_reminder(self, telegram_id: int, text: str, app_url: str) -> None:
        keyboard = None
        if app_url:
            button = InlineKeyboardButton(text="Открыть Trainy", web_app=WebAppInfo(url=app_url))
            keyboard = InlineKeyboardMarkup(inline_keyboard=[[button]])
        await self._bot.send_message(telegram_id, text, reply_markup=keyboard)

    async def delete(self, telegram_id: int, message_id: int) -> None:
        await self._bot.delete_message(telegram_id, message_id)

    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None:
        await self._bot.send_document(telegram_id, BufferedInputFile(content, filename=name))
