from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.domain.entities.survey import SurveyStep
from app.domain.interfaces.messenger import IMessenger
from app.domain.services.bot_texts import OPEN_BUTTON, REST_OVER, pick


def survey_keyboard(step: SurveyStep, app_url: str) -> InlineKeyboardMarkup | None:
    """One button per row: the answers are long phrases."""
    rows = [[InlineKeyboardButton(text=b.label, callback_data=b.data)] for b in step.buttons]
    if step.open_app and app_url:
        button = InlineKeyboardButton(
            text=pick(OPEN_BUTTON, step.language), web_app=WebAppInfo(url=app_url)
        )
        rows.append([button])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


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

    async def send_rest_over(self, telegram_id: int, language: str) -> int:
        return (await self._bot.send_message(telegram_id, pick(REST_OVER, language))).message_id

    async def send_reminder(
        self,
        telegram_id: int,
        text: str,
        app_url: str,
        language: str = "ru",
        *,
        html: bool = False,
    ) -> None:
        keyboard = None
        if app_url:
            button = InlineKeyboardButton(
                text=pick(OPEN_BUTTON, language), web_app=WebAppInfo(url=app_url)
            )
            keyboard = InlineKeyboardMarkup(inline_keyboard=[[button]])
        await self._bot.send_message(
            telegram_id, text, reply_markup=keyboard, parse_mode=ParseMode.HTML if html else None
        )

    async def send_survey(self, telegram_id: int, step: SurveyStep, app_url: str) -> None:
        keyboard = survey_keyboard(step, app_url)
        await self._bot.send_message(telegram_id, step.text, reply_markup=keyboard)

    async def delete(self, telegram_id: int, message_id: int) -> None:
        await self._bot.delete_message(telegram_id, message_id)

    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None:
        await self._bot.send_document(telegram_id, BufferedInputFile(content, filename=name))
