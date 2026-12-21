import logging
from datetime import UTC, datetime
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    User,
)

from app.application.use_cases.access_requests import RequestOutcome
from app.core.container import Container
from app.domain.entities.access_request import NewAccessRequestEntity
from app.domain.entities.imports import NewImportEntity
from app.domain.entities.survey import SurveyReply
from app.domain.entities.user import NewUserEntity
from app.domain.exceptions import InvalidImportFileError
from app.domain.services.bot_texts import (
    ACCESS_CLOSED,
    ACCESS_GRANTED,
    ACCESS_REFUSED,
    ACCESS_REQUEST_FOR_OWNER,
    BAD_FILE,
    CHOOSE_LANGUAGE,
    COMING_SOON,
    FILE_RECEIVED,
    GREETING,
    LANGUAGE_NAMES,
    NOT_CONFIGURED,
    OWNER_ALREADY_DECIDED,
    OWNER_APPROVE_BUTTON,
    OWNER_APPROVED_MARK,
    OWNER_DENIED_MARK,
    OWNER_DENY_BUTTON,
    OWNER_ONLY,
    REQUEST_BUTTON,
    REQUEST_DENIED,
    REQUEST_PENDING,
    REQUEST_SENT,
    pick,
)
from app.infrastructure.bot.messenger import survey_keyboard
from app.infrastructure.bot.webapp import WebAppAddress

_logger = logging.getLogger(__name__)

WELCOME_PICTURE = Path(__file__).parent / "assets" / "welcome.png"
# Matches the limit of the upload through the app.
MAX_FILE_BYTES = 5_000_000
_LANGUAGES = ("ru", "en")


# Languages whose speakers get the Russian interface, as in the app itself.
_RUSSIAN_CODES = {"ru", "uk", "be", "kk"}


def _language_of(user: User, stored: str | None = None) -> str:
    """The language the app last used; before the first visit, the one of Telegram."""
    if stored in ("ru", "en"):
        return str(stored)
    code = (user.language_code or "ru").split("-")[0].lower()
    return "ru" if code in _RUSSIAN_CODES else "en"


def _language_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text=LANGUAGE_NAMES[code], callback_data=f"lang:{code}")
        for code in _LANGUAGES
    ]
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def _decision_keyboard(telegram_id: int) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text=OWNER_APPROVE_BUTTON, callback_data=f"acc:y:{telegram_id}"),
        InlineKeyboardButton(text=OWNER_DENY_BUTTON, callback_data=f"acc:n:{telegram_id}"),
    ]
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def build_router(
    container: Container,
    allowed_telegram_ids: frozenset[int],
    address: WebAppAddress,
    admin_telegram_ids: frozenset[int] = frozenset(),
    approver_username: str = "",
    retry_days: int = 7,
) -> Router:
    router = Router()

    async def show_entry(bot: Bot, telegram_id: int, language: str) -> None:
        """The menu for those who may enter; the request button for the others."""
        async with container.request_scope(language) as scope:
            allowed = await scope.access_policy().is_allowed(telegram_id)
        if not allowed:
            button = InlineKeyboardButton(
                text=pick(REQUEST_BUTTON, language), callback_data=f"req:{language}"
            )
            await bot.send_message(
                telegram_id,
                pick(ACCESS_CLOSED, language),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[[button]]),
            )
            return
        keyboard = address.keyboard(language)
        if keyboard is None:
            await bot.send_message(telegram_id, pick(NOT_CONFIGURED, language))
            return
        await bot.send_photo(
            telegram_id,
            FSInputFile(WELCOME_PICTURE),
            caption=pick(GREETING, language),
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )

    @router.message(CommandStart())
    async def start(message: Message, bot: Bot) -> None:
        if message.from_user is None:
            return
        async with container.request_scope() as scope:
            stored = await scope.bot_language().stored(message.from_user.id)
        if stored is None:
            await message.answer(CHOOSE_LANGUAGE, reply_markup=_language_keyboard())
            return
        await show_entry(bot, message.from_user.id, stored)

    @router.message(F.document)
    async def receive_file(message: Message, bot: Bot) -> None:
        sender, document = message.from_user, message.document
        if sender is None:
            return
        language = _language_of(sender)
        async with container.request_scope() as scope:
            allowed = await scope.access_policy().is_allowed(sender.id)
        if not allowed:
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

    @router.message(Command("language"))
    async def change_language(message: Message) -> None:
        await message.answer(CHOOSE_LANGUAGE, reply_markup=_language_keyboard())

    @router.callback_query(F.data.startswith("lang:"))
    async def choose_language(callback: CallbackQuery, bot: Bot) -> None:
        person, language = callback.from_user, (callback.data or "")[5:]
        if language not in _LANGUAGES:
            await callback.answer()
            return
        async with container.request_scope(language) as scope:
            await scope.bot_language().choose(
                NewUserEntity(telegram_id=person.id, first_name=person.first_name), language
            )
        await callback.answer()
        if isinstance(callback.message, Message):
            await callback.message.edit_reply_markup(reply_markup=None)
        await show_entry(bot, person.id, language)

    @router.callback_query(F.data.startswith("req:"))
    async def ask_access(callback: CallbackQuery, bot: Bot) -> None:
        person, language = callback.from_user, (callback.data or "")[4:]
        if language not in _LANGUAGES:
            await callback.answer()
            return
        await callback.answer()
        if isinstance(callback.message, Message):
            await callback.message.edit_reply_markup(reply_markup=None)
        newcomer = NewAccessRequestEntity(person.id, person.first_name, person.username, language)
        async with container.request_scope(language) as scope:
            result = await scope.request_access().execute(newcomer, datetime.now(UTC))
        if result.outcome is RequestOutcome.SUBMITTED:
            await bot.send_message(person.id, pick(REQUEST_SENT, language))
            await _tell_owners(bot, newcomer)
        elif result.outcome is RequestOutcome.PENDING:
            await bot.send_message(person.id, pick(REQUEST_PENDING, language))
        elif result.outcome is RequestOutcome.DENIED:
            text = pick(REQUEST_DENIED, language).format(days=retry_days)
            await bot.send_message(person.id, text)
        else:
            await show_entry(bot, person.id, language)

    async def _tell_owners(bot: Bot, newcomer: NewAccessRequestEntity) -> None:
        text = ACCESS_REQUEST_FOR_OWNER.format(
            name=newcomer.first_name,
            username=f"@{newcomer.username}" if newcomer.username else "—",
            telegram_id=newcomer.telegram_id,
            language=newcomer.language or "—",
        )
        keyboard = _decision_keyboard(newcomer.telegram_id)
        for admin_id in admin_telegram_ids:
            try:
                await bot.send_message(admin_id, text, reply_markup=keyboard)
            except Exception:
                _logger.warning("Could not tell an admin about an access request", exc_info=True)

    @router.callback_query(F.data.regexp(r"^acc:[yn]:\d+$"))
    async def decide(callback: CallbackQuery, bot: Bot) -> None:
        owner = callback.from_user
        is_approver = (
            owner.id in admin_telegram_ids
            and bool(approver_username)
            and (owner.username or "").lower() == approver_username.lower()
        )
        if not is_approver:
            await callback.answer(OWNER_ONLY, show_alert=True)
            return
        _, answer, telegram_id = (callback.data or "").split(":")
        approve = answer == "y"
        async with container.request_scope() as scope:
            decided = await scope.decide_access().execute(
                int(telegram_id), approve, datetime.now(UTC)
            )
        if decided is None:
            await callback.answer(OWNER_ALREADY_DECIDED, show_alert=True)
        else:
            await callback.answer()
        if isinstance(callback.message, Message):
            mark = OWNER_APPROVED_MARK if approve else OWNER_DENIED_MARK
            if decided is None:
                await callback.message.edit_reply_markup(reply_markup=None)
            else:
                await callback.message.edit_text(f"{callback.message.text}\n\n{mark}")
        if decided is None:
            return
        language = decided.language or "ru"
        if approve:
            await bot.send_message(decided.telegram_id, pick(ACCESS_GRANTED, language))
            await show_entry(bot, decided.telegram_id, language)
        else:
            text = pick(ACCESS_REFUSED, language).format(days=retry_days)
            await bot.send_message(decided.telegram_id, text)

    async def _send_reply(bot: Bot, telegram_id: int, reply: SurveyReply) -> None:
        keyboard = survey_keyboard(reply.step, address.url)
        await bot.send_message(telegram_id, reply.step.text, reply_markup=keyboard)

    @router.callback_query(F.data.regexp(r"^sv:\w+:\w+:\w+$"))
    async def answer_survey(callback: CallbackQuery, bot: Bot) -> None:
        _, touch, question, choice = (callback.data or "").split(":")
        async with container.request_scope() as scope:
            reply = await scope.answer_survey().choose(
                callback.from_user.id, touch, question, choice, datetime.now(UTC)
            )
        await callback.answer()
        if isinstance(callback.message, Message):
            if reply is None:
                # Answered before, or an old message: the buttons only mislead.
                await callback.message.edit_reply_markup(reply_markup=None)
            else:
                # The chosen answer stays under the question; the buttons go.
                await callback.message.edit_text(f"{callback.message.text}\n\n→ {reply.chosen}")
        if reply is not None:
            await _send_reply(bot, callback.from_user.id, reply)

    # Words after "I will write"; commands are not words.
    @router.message(F.text, ~F.text.startswith("/"))
    async def survey_words(message: Message, bot: Bot) -> None:
        if message.from_user is None or message.text is None:
            return
        async with container.request_scope() as scope:
            reply = await scope.answer_survey().write(
                message.from_user.id, message.text, datetime.now(UTC)
            )
        if reply is not None:
            await _send_reply(bot, message.from_user.id, reply)

    return router
