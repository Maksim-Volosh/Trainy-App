from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings
from app.core.container import Container
from tests.integration.conftest import ALLOWED_ID, InitDataFactory
from tests.integration.test_workouts import FakeMessenger, headers

NOW = datetime(2030, 1, 1, tzinfo=UTC)


async def sql(settings: Settings, statement: str) -> int | None:
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as connection:
        result = await connection.execute(
            text(statement), {"id": ALLOWED_ID, "seen": NOW - timedelta(days=720)}
        )
        value = result.scalar() if result.returns_rows else None
    await engine.dispose()
    return None if value is None else int(value)


async def clean_up(settings: Settings, messenger: FakeMessenger, now: datetime) -> tuple[int, int]:
    container = Container(settings, messenger)
    async with container.request_scope() as scope:
        result = await scope.delete_inactive_users().execute(now, "https://example.test")
    await container.close()
    return result


async def test_an_account_nobody_opens_is_warned_and_then_deleted_after_the_warning_period(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    await client.get("/api/me", headers=headers(make_init_data))
    count = "SELECT count(*) FROM users WHERE telegram_id = :id"
    await sql(settings, "UPDATE users SET last_seen_at = :seen WHERE telegram_id = :id")
    messenger = FakeMessenger()

    assert await clean_up(settings, messenger, NOW) == (1, 0)
    assert [telegram_id for telegram_id, _, _ in messenger.reminders] == [ALLOWED_ID]
    # The warning goes once; the user is not deleted before the period ends.
    assert await clean_up(settings, messenger, NOW + timedelta(days=10)) == (0, 0)
    assert len(messenger.reminders) == 1
    assert await sql(settings, count) == 1

    assert await clean_up(settings, messenger, NOW + timedelta(days=31)) == (0, 1)
    assert await sql(settings, count) == 0


async def test_an_active_account_is_kept_and_a_user_who_came_back_is_not_deleted(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    await client.get("/api/me", headers=headers(make_init_data))
    count = "SELECT count(*) FROM users WHERE telegram_id = :id"
    messenger = FakeMessenger()
    assert await clean_up(settings, messenger, datetime.now(UTC)) == (0, 0)

    await sql(settings, "UPDATE users SET last_seen_at = :seen WHERE telegram_id = :id")
    assert await clean_up(settings, messenger, NOW) == (1, 0)
    # The user opens the app after the warning: the visit is newer than it.
    visit = (
        "UPDATE users SET last_seen_at = CAST(:seen AS timestamptz) + interval '725 days' "
        "WHERE telegram_id = :id"
    )
    await sql(settings, visit)
    assert await clean_up(settings, messenger, NOW + timedelta(days=40)) == (0, 0)
    assert await sql(settings, count) == 1
