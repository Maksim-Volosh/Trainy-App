from aiogram import Bot

from app.domain.interfaces.messenger import IMessenger

REST_OVER = "Отдых закончен — {exercise}, подход {number}"


class TelegramMessenger(IMessenger):
    def __init__(self, bot: Bot) -> None:
        self._bot = bot

    async def send_rest_over(self, telegram_id: int, exercise_name: str, set_number: int) -> int:
        text = REST_OVER.format(exercise=exercise_name, number=set_number)
        return (await self._bot.send_message(telegram_id, text)).message_id

    async def delete(self, telegram_id: int, message_id: int) -> None:
        await self._bot.delete_message(telegram_id, message_id)
