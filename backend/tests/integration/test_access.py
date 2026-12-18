import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import asyncpg
import pytest
from aiogram import Router
from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.domain.entities.access_request import NewAccessRequestEntity
from app.domain.services.bot_texts import ACCESS_CLOSED, CHOOSE_LANGUAGE
from app.infrastructure.bot.handlers import build_router
from app.infrastructure.bot.webapp import WebAppAddress
from tests.integration.conftest import ALLOWED_ID, InitDataFactory

STRANGER = 777
OWNER = ALLOWED_ID
NOW = datetime(2026, 12, 18, 12, tzinfo=UTC)


@pytest.fixture
async def container(settings: Settings, database: asyncpg.Connection) -> AsyncIterator[Container]:
    await database.execute("DELETE FROM access_requests")
    container = Container(settings)
    yield container
    await container.close()


def newcomer(language: str | None = "ru") -> NewAccessRequestEntity:
    return NewAccessRequestEntity(STRANGER, "Аня", "anya", language)


async def request(container: Container, now: datetime = NOW) -> str:
    async with container.request_scope() as scope:
        return (await scope.request_access().execute(newcomer(), now)).outcome.value


async def decide(container: Container, approve: bool, now: datetime = NOW) -> bool:
    async with container.request_scope() as scope:
        return await scope.decide_access().execute(STRANGER, approve, now) is not None


async def test_request_waits_then_is_approved(
    container: Container, database: asyncpg.Connection
) -> None:
    assert await request(container) == "submitted"
    assert await request(container) == "pending"
    assert await decide(container, True)
    assert await request(container) == "approved"
    assert not await decide(container, False)  # decided already: nothing changes
    assert await database.fetchval("SELECT status FROM access_requests") == "approved"


async def test_denied_person_may_ask_again_after_seven_days(container: Container) -> None:
    await request(container)
    assert await decide(container, False)

    assert await request(container, NOW + timedelta(days=6)) == "denied"
    assert await request(container, NOW + timedelta(days=7)) == "submitted"
    assert await request(container, NOW + timedelta(days=7)) == "pending"


async def test_parallel_requests_open_one(
    container: Container, database: asyncpg.Connection
) -> None:
    results = await asyncio.gather(*(request(container) for _ in range(5)))

    assert sorted(results) == ["pending"] * 4 + ["submitted"]
    assert await database.fetchval("SELECT count(*) FROM access_requests") == 1


async def test_parallel_decisions_have_one_winner(container: Container) -> None:
    await request(container)

    results = await asyncio.gather(decide(container, True), decide(container, False))

    assert sorted(results) == [False, True]


async def test_approved_person_enters_the_app(
    client: AsyncClient,
    container: Container,
    database: asyncpg.Connection,
    make_init_data: InitDataFactory,
) -> None:
    headers = {"X-Init-Data": make_init_data(STRANGER)}
    assert (await client.get("/api/me", headers=headers)).status_code == 403

    await request(container)
    assert (await client.get("/api/me", headers=headers)).status_code == 403  # pending

    await decide(container, True)
    assert (await client.get("/api/me", headers=headers)).status_code == 200

    await database.execute("DELETE FROM access_requests")
    assert (await client.get("/api/me", headers=headers)).status_code == 403


class Chat:
    """A router with a fake bot: everything the bot sends is recorded."""

    def __init__(self, settings: Settings, container: Container, username: str = "Ne_problem"):
        self.bot = SimpleNamespace(send_message=AsyncMock(), send_photo=AsyncMock())
        self.router: Router = build_router(
            container,
            settings.allowed_telegram_ids,
            WebAppAddress("https://app.test"),
            frozenset({OWNER}),
            username,
        )

    def person(self, telegram_id: int, username: str | None = None) -> SimpleNamespace:
        return SimpleNamespace(
            id=telegram_id, first_name="Аня", username=username, language_code="ru"
        )

    async def start(self, telegram_id: int) -> Any:
        message = SimpleNamespace(from_user=self.person(telegram_id), answer=AsyncMock())
        await self.router.message.handlers[0].callback(message, bot=self.bot)
        return message.answer

    async def press(self, data: str, sender: SimpleNamespace) -> Any:
        callback = SimpleNamespace(from_user=sender, data=data, message=None, answer=AsyncMock())
        for handler in self.router.callback_query.handlers:
            if all(item.callback(callback) for item in handler.filters or []):
                await handler.callback(callback, bot=self.bot)
                break
        return callback.answer


async def test_start_asks_the_language_first(settings: Settings, container: Container) -> None:
    chat = Chat(settings, container)

    answer = await chat.start(STRANGER)

    assert answer.await_args is not None
    assert answer.await_args.args[0] == CHOOSE_LANGUAGE
    chat.bot.send_photo.assert_not_awaited()


async def test_stranger_chooses_language_and_requests_access(
    settings: Settings, container: Container, database: asyncpg.Connection
) -> None:
    chat = Chat(settings, container)
    anya = chat.person(STRANGER, "anya")

    await chat.press("lang:en", anya)
    first = chat.bot.send_message.await_args_list[0]
    assert first.args[:2] == (STRANGER, ACCESS_CLOSED["en"])

    await chat.press("req:en", anya)
    sent = [call.args[0] for call in chat.bot.send_message.await_args_list]
    assert sent == [STRANGER, STRANGER, OWNER]
    owner_text = chat.bot.send_message.await_args_list[-1].args[1]
    assert "@anya" in owner_text
    assert await database.fetchval("SELECT language FROM access_requests") == "en"
    # The language is now known, so /start goes straight on.
    await chat.start(STRANGER)
    assert chat.bot.send_message.await_args.args[1] == ACCESS_CLOSED["en"]


async def test_only_the_owner_account_decides(
    settings: Settings, container: Container, database: asyncpg.Connection
) -> None:
    chat = Chat(settings, container)
    await request(container)

    impostor = chat.person(999, "Ne_problem")  # right name, not an admin
    wrong_admin = chat.person(OWNER, "someone_else")
    for sender in (impostor, wrong_admin):
        answer = await chat.press(f"acc:y:{STRANGER}", sender)
        assert answer.await_args is not None
        assert answer.await_args.kwargs["show_alert"] is True
    assert await database.fetchval("SELECT status FROM access_requests") == "pending"

    await chat.press(f"acc:y:{STRANGER}", chat.person(OWNER, "ne_problem"))
    assert await database.fetchval("SELECT status FROM access_requests") == "approved"
    texts = [call.args[1] for call in chat.bot.send_message.await_args_list]
    assert any("Доступ открыт" in text for text in texts)
    chat.bot.send_photo.assert_awaited_once()


async def test_denial_is_polite_and_final_for_a_week(
    settings: Settings, container: Container, database: asyncpg.Connection
) -> None:
    chat = Chat(settings, container)
    await request(container, datetime.now(UTC))

    await chat.press(f"acc:n:{STRANGER}", chat.person(OWNER, "Ne_problem"))
    assert await database.fetchval("SELECT status FROM access_requests") == "denied"
    assert "через 7 дн" in chat.bot.send_message.await_args.args[1]

    chat.bot.send_message.reset_mock()
    await chat.press("req:ru", chat.person(STRANGER))
    assert "через 7 дн" in chat.bot.send_message.await_args.args[1]
    assert await database.fetchval("SELECT status FROM access_requests") == "denied"


async def test_allowed_person_gets_the_menu_with_the_language_for_the_app(
    settings: Settings, container: Container, database: asyncpg.Connection
) -> None:
    chat = Chat(settings, container)

    await chat.press("lang:en", chat.person(OWNER))

    assert await database.fetchval("SELECT language FROM users") == "en"
    keyboard = chat.bot.send_photo.await_args.kwargs["reply_markup"]
    assert keyboard.inline_keyboard[0][0].web_app.url == "https://app.test?lang=en"
    # Chosen once: the next /start sends the menu at once.
    answer = await chat.start(OWNER)
    answer.assert_not_awaited()
    assert chat.bot.send_photo.await_count == 2
