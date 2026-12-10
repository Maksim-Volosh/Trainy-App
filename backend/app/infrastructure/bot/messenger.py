from aiogram import Bot
from aiogram.types import BufferedInputFile

from app.domain.interfaces.messenger import IMessenger

REST_OVER = "Отдых закончен — {exercise}, подход {number}"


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

    async def send_rest_over(self, telegram_id: int, exercise_name: str, set_number: int) -> int:
        text = REST_OVER.format(exercise=exercise_name, number=set_number)
        return (await self._bot.send_message(telegram_id, text)).message_id

    async def delete(self, telegram_id: int, message_id: int) -> None:
        await self._bot.delete_message(telegram_id, message_id)

    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None:
        await self._bot.send_document(telegram_id, BufferedInputFile(content, filename=name))
