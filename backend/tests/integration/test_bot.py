from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import asyncpg
import pytest

from app.core.config import Settings
from app.core.container import Container
from app.domain.services.bot_texts import BAD_FILE, COMING_SOON
from app.infrastructure.bot.handlers import build_router
from app.infrastructure.bot.webapp import WebAppAddress
from tests.integration.conftest import ALLOWED_ID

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
