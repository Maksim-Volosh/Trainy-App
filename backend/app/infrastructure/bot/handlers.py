from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from app.core.container import Container
from app.domain.entities.imports import NewImportEntity
from app.domain.entities.user import NewUserEntity
from app.domain.exceptions import InvalidImportFileError

GREETING = "Trainy записывает тренировки и подсказывает, что делать дальше."
OPEN_BUTTON = "Открыть Trainy"
COMING_SOON = "Trainy скоро откроется."
NOT_CONFIGURED = "Адрес приложения ещё не настроен."
FILE_RECEIVED = (
    "Файл получен: тренировок {workouts}, подходов {sets}.\n"
    "Открой Trainy → «Импорт из FitNotes», чтобы проверить упражнения и загрузить."
)
BAD_FILE = "Это не похоже на экспорт FitNotes. Нужен CSV из FitNotes."
# Matches the limit of the upload through the app.
MAX_FILE_BYTES = 5_000_000


def build_router(
    container: Container, allowed_telegram_ids: frozenset[int], webapp_url: str
) -> Router:
    router = Router()
    keyboard = None
    if webapp_url:
        button = InlineKeyboardButton(text=OPEN_BUTTON, web_app=WebAppInfo(url=webapp_url))
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[button]])

    @router.message(CommandStart())
    async def start(message: Message) -> None:
        if message.from_user is None or message.from_user.id not in allowed_telegram_ids:
            await message.answer(COMING_SOON)
            return
        await message.answer(GREETING if keyboard else NOT_CONFIGURED, reply_markup=keyboard)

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
        await message.answer(text, reply_markup=keyboard)

    return router
