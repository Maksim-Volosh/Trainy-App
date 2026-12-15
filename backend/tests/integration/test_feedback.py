import asyncio
from datetime import UTC, date, datetime

import asyncpg
from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from tests.integration.conftest import OTHER_ID, InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import FakeMessenger, exercise_ids, headers


async def notify(settings: Settings, messenger: FakeMessenger) -> int:
    container = Container(settings, messenger)
    async with container.request_scope() as scope:
        sent = await scope.send_feedback_to_owner().execute(datetime.now(UTC))
    await container.close()
    return sent


async def test_feedback_is_kept_and_told_to_the_owner_once(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = headers(make_init_data, OTHER_ID)
    body = {"kind": "bug", "text": "  Не сохраняется подход  ", "app_version": "0.1.0"}
    assert (await client.post("/api/me/feedback", json=body, headers=auth)).status_code == 204
    empty = {**body, "text": "   "}
    assert (await client.post("/api/me/feedback", json=empty, headers=auth)).status_code == 422
    long = {**body, "text": "я" * (settings.feedback_max_length + 1)}
    assert (await client.post("/api/me/feedback", json=long, headers=auth)).status_code == 422

    messenger = FakeMessenger()
    # Two passes at once: the message still goes out only once.
    sent = await asyncio.gather(notify(settings, messenger), notify(settings, messenger))
    assert sorted(sent) == [0, 1]
    assert len(messenger.reminders) == 1
    telegram_id, text, url = messenger.reminders[0]
    assert telegram_id in settings.admin_telegram_ids and url == ""
    assert "Не сохраняется подход" in text and text.startswith("Ошибка от Макс")
    assert await notify(settings, messenger) == 0


async def test_only_an_admin_sees_the_overview(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    admin, user = headers(make_init_data), headers(make_init_data, OTHER_ID)
    assert (await client.get("/api/me", headers=admin)).json()["is_admin"] is True
    assert (await client.get("/api/me", headers=user)).json()["is_admin"] is False
    assert (await client.get("/api/admin/overview", headers=user)).status_code == 403

    note = {"kind": "idea", "text": "Хочу тёмную тему", "app_version": "0.1.0"}
    await client.post("/api/me/feedback", json=note, headers=user)
    overview = (await client.get("/api/admin/overview", headers=admin)).json()
    assert overview["users_total"] == 2 and overview["users_week"] == 2
    assert overview["feedback"][0]["text"] == "Хочу тёмную тему"
    assert overview["feedback"][0]["kind"] == "idea"
    # The visit is remembered at the first request.
    assert all(u["last_seen_at"] is not None for u in overview["users"])


async def test_deleting_the_account_takes_everything_of_the_user(
    client: AsyncClient,
    make_init_data: InitDataFactory,
    database: asyncpg.Connection,
) -> None:
    auth, other = headers(make_init_data), headers(make_init_data, OTHER_ID)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, date.today(), 40)
    own = {
        "name": "Моя тяга",
        "primary_muscles": ["lats"],
        "secondary_muscles": [],
        "equipment": "barbell",
        "movement_type": "horizontal_pull",
        "is_compound": True,
        "weight_type": "total",
        "step": 2.5,
    }
    assert (await client.post("/api/exercises", json=own, headers=auth)).status_code == 201
    assert await database.fetchval("SELECT count(*) FROM workouts") == 1
    await client.get("/api/me", headers=other)

    assert (await client.delete("/api/me", headers=auth)).status_code == 204

    users = await database.fetchval("SELECT count(*) FROM users")
    assert users == 1
    for table in ("workouts", "exercise_settings", "feedback"):
        assert await database.fetchval(f"SELECT count(*) FROM {table}") == 0
    assert await database.fetchval("SELECT count(*) FROM exercises WHERE owner_id IS NOT NULL") == 0
    # The seeded library is still there.
    assert await database.fetchval("SELECT count(*) FROM exercises") > 100
