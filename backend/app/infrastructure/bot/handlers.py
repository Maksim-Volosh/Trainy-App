from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile, Message

from app.core.container import Container
from app.domain.entities.imports import NewImportEntity
from app.domain.entities.user import NewUserEntity
from app.domain.exceptions import InvalidImportFileError
from app.infrastructure.bot.webapp import WebAppAddress

GREETING = (
    "<b>Trainy — журнал тренировок, который думает вместе с тобой.</b>\n\n"
    "⚡ Подход записывается за пару касаний\n"
    "🎯 На следующую тренировку получишь вес и повторения по своей истории\n"
    "🧠 К каждому совету есть объяснение, почему именно так. "
    "Цифры считает алгоритм, а не ИИ\n"
    "🏆 Рекорды и нагрузка по мышцам всегда перед глазами\n\n"
    "Решаешь всегда ты. Начнём?"
)
WELCOME_PICTURE = Path(__file__).parent / "assets" / "welcome.png"
COMING_SOON = "Trainy скоро откроется."
NOT_CONFIGURED = "Адрес приложения ещё не настроен."
FILE_RECEIVED = (
    "Файл получен: тренировок {workouts}, подходов {sets}.\n"
    "Открой Trainy → «Импорт из другого приложения», чтобы проверить упражнения и загрузить."
)
BAD_FILE = "Это не похоже на экспорт FitNotes, Hevy или Lifta. Нужен CSV из одного из них."
# Matches the limit of the upload through the app.
MAX_FILE_BYTES = 5_000_000


def build_router(
    container: Container, allowed_telegram_ids: frozenset[int], address: WebAppAddress
) -> Router:
    router = Router()

    @router.message(CommandStart())
    async def start(message: Message) -> None:
        if message.from_user is None or message.from_user.id not in allowed_telegram_ids:
            await message.answer(COMING_SOON)
            return
        keyboard = address.keyboard()
        if keyboard is None:
            await message.answer(NOT_CONFIGURED)
            return
        await message.answer_photo(
            FSInputFile(WELCOME_PICTURE),
            caption=GREETING,
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )

    @router.message(F.document)
    async def receive_file(message: Message, bot: Bot) -> None:
        sender, document = message.from_user, message.document
        if sender is None or sender.id not in allowed_telegram_ids:
            await message.answer(COMING_SOON)
            return
        assert document is not None
        if (document.file_size or 0) > MAX_FILE_BYTES:
            await message.answer(BAD_FILE)
            return
        buffer = await bot.download(document)
        assert buffer is not None
        try:
            content = buffer.read().decode("utf-8-sig")
            async with container.request_scope() as scope:
                user = await scope.register_user().execute(
                    NewUserEntity(telegram_id=sender.id, first_name=sender.first_name)
                )
                preview = await scope.upload_import().execute(
                    NewImportEntity(user.id, (document.file_name or "file.csv")[:255], content)
                )
        except UnicodeDecodeError, InvalidImportFileError:
            await message.answer(BAD_FILE)
            return
        text = FILE_RECEIVED.format(workouts=preview.workouts, sets=preview.sets)
        await message.answer(text, reply_markup=address.keyboard())

    return router
