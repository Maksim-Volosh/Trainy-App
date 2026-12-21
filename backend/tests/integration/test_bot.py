from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import asyncpg
import pytest
from aiogram import Router
from aiogram.types import CallbackQuery, Chat, Message, User
from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.domain.services.bot_texts import BAD_FILE, COMING_SOON
from app.infrastructure.bot.handlers import build_router
from app.infrastructure.bot.webapp import WebAppAddress
from tests.integration.conftest import ALLOWED_ID, InitDataFactory
from tests.integration.test_workouts import headers

FILE = (
    "﻿Date,Exercise,Category,Weight,Weight Unit,Reps,Distance,Distance Unit,Time,Comment\n"
    "2024-11-05,Barbell Curl,Biceps,20.0,kgs,12,,,,\n"
).encode()


async def send_file(settings: Settings, sender_id: int, content: bytes) -> str:
    container = Container(settings)
    router = build_router(container, settings.allowed_telegram_ids, WebAppAddress())
    receive_file = router.message.handlers[1].callback
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=sender_id, first_name="Макс", language_code="ru"),
        document=SimpleNamespace(file_size=len(content), file_name="export.csv"),
        answer=AsyncMock(),
    )
    bot = SimpleNamespace(download=AsyncMock(return_value=BytesIO(content)))
    await receive_file(message, bot=bot)
    await container.close()
    return str(message.answer.await_args.args[0])


async def test_file_sent_to_the_bot_waits_in_the_app(
    settings: Settings, database: asyncpg.Connection
) -> None:
    answer = await send_file(settings, ALLOWED_ID, FILE)

    assert "тренировок 1, подходов 1" in answer
    assert await database.fetchval("SELECT count(*) FROM imports WHERE mapping IS NULL") == 1
    assert await database.fetchval("SELECT count(*) FROM sets") == 0


@pytest.mark.parametrize(
    ("sender_id", "content", "expected"),
    [
        (ALLOWED_ID, b"a,b\n", BAD_FILE["ru"]),
        (ALLOWED_ID, b"\xff\xfe\x00", BAD_FILE["ru"]),
        (7, FILE, COMING_SOON["ru"]),
    ],
)
async def test_bot_refuses(
    settings: Settings,
    database: asyncpg.Connection,
    sender_id: int,
    content: bytes,
    expected: str,
) -> None:
    assert await send_file(settings, sender_id, content) == expected
    assert await database.fetchval("SELECT count(*) FROM imports") == 0


def _handler(router: Router, observer: str, name: str) -> Callable[..., Awaitable[None]]:
    handlers = getattr(router, observer).handlers
    found: Callable[..., Awaitable[None]] = next(
        h.callback for h in handlers if h.callback.__name__ == name
    )
    return found


async def test_a_button_of_the_survey_and_the_words_after_it_reach_the_bot_and_the_answers(
    client: AsyncClient,
    make_init_data: InitDataFactory,
    settings: Settings,
    database: asyncpg.Connection,
) -> None:
    await client.get("/api/me", headers=headers(make_init_data))
    container = Container(settings)
    router = build_router(container, settings.allowed_telegram_ids, WebAppAddress())
    person = User(id=ALLOWED_ID, is_bot=False, first_name="Макс")
    chat = Chat(id=ALLOWED_ID, type="private")
    when = datetime.now(UTC)
    asked = Message(message_id=1, date=when, chat=chat, text="Всё было понятно?")
    press = CallbackQuery(
        id="1", from_user=person, chat_instance="c", data="sv:t1:q1:confused", message=asked
    )
    api = AsyncMock()
    asked.as_(api)
    press.as_(api)

    await _handler(router, "callback_query", "answer_survey")(press, bot=api)

    sent = [call.args[0] for call in api.await_args_list]
    assert [type(m).__name__ for m in sent] == ["AnswerCallbackQuery", "EditMessageText"]
    assert sent[1].text.endswith("→ Кое-что запутало")
    api.send_message.assert_awaited_once()
    assert "Напиши парой слов" in api.send_message.await_args.args[1]

    words = Message(message_id=2, date=when, chat=chat, from_user=person, text="не понял кнопку")
    await _handler(router, "message", "survey_words")(words, bot=api)
    assert await database.fetchval("SELECT text FROM survey_answers") == "не понял кнопку"
    assert api.send_message.await_count == 2

    # Words nobody asked for get no answer.
    await _handler(router, "message", "survey_words")(words, bot=api)
    assert api.send_message.await_count == 2
    await container.close()
