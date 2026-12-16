from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile, Message, User

from app.core.container import Container
from app.domain.entities.imports import NewImportEntity
from app.domain.entities.user import NewUserEntity
from app.domain.exceptions import InvalidImportFileError
from app.domain.services.bot_texts import (
    BAD_FILE,
    COMING_SOON,
    FILE_RECEIVED,
    GREETING,
    NOT_CONFIGURED,
    pick,
)
from app.infrastructure.bot.webapp import WebAppAddress

WELCOME_PICTURE = Path(__file__).parent / "assets" / "welcome.png"
# Matches the limit of the upload through the app.
MAX_FILE_BYTES = 5_000_000


# Languages whose speakers get the Russian interface, as in the app itself.
_RUSSIAN_CODES = {"ru", "uk", "be", "kk"}


def _language_of(user: User, stored: str | None = None) -> str:
    """The language the app last used; before the first visit, the one of Telegram."""
    if stored in ("ru", "en"):
        return str(stored)
    code = (user.language_code or "ru").split("-")[0].lower()
    return "ru" if code in _RUSSIAN_CODES else "en"


def build_router(
    container: Container, allowed_telegram_ids: frozenset[int], address: WebAppAddress
) -> Router:
    router = Router()

    @router.message(CommandStart())
    async def start(message: Message) -> None:
        if message.from_user is None:
            return
        language = _language_of(message.from_user)
        if message.from_user.id not in allowed_telegram_ids:
            await message.answer(pick(COMING_SOON, language))
            return
        keyboard = address.keyboard(language)
        if keyboard is None:
            await message.answer(pick(NOT_CONFIGURED, language))
            return
        await message.answer_photo(
            FSInputFile(WELCOME_PICTURE),
            caption=pick(GREETING, language),
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )

    @router.message(F.document)
    async def receive_file(message: Message, bot: Bot) -> None:
        sender, document = message.from_user, message.document
        if sender is None:
            return
        language = _language_of(sender)
        if sender.id not in allowed_telegram_ids:
            await message.answer(pick(COMING_SOON, language))
            return
        assert document is not None
        if (document.file_size or 0) > MAX_FILE_BYTES:
            await message.answer(pick(BAD_FILE, language))
            return
        buffer = await bot.download(document)
        assert buffer is not None
        try:
            content = buffer.read().decode("utf-8-sig")
            async with container.request_scope() as scope:
                user = await scope.register_user().execute(
                    NewUserEntity(telegram_id=sender.id, first_name=sender.first_name)
                )
                language = _language_of(sender, user.language)
                preview = await scope.upload_import().execute(
                    NewImportEntity(user.id, (document.file_name or "file.csv")[:255], content)
                )
        except UnicodeDecodeError, InvalidImportFileError:
            await message.answer(pick(BAD_FILE, language))
            return
        text = pick(FILE_RECEIVED, language).format(workouts=preview.workouts, sets=preview.sets)
        await message.answer(text, reply_markup=address.keyboard(language))

    return router
