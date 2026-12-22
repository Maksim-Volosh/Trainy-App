from collections.abc import AsyncIterator
from datetime import date, timedelta

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.main import create_app
from tests.integration.conftest import InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import FakeMessenger, exercise_ids, headers

TODAY = date.today()


@pytest.fixture
async def spoken(
    settings: Settings, database: asyncpg.Connection
) -> AsyncIterator[tuple[AsyncClient, FakeMessenger]]:
    messenger = FakeMessenger()
    app = create_app()
    app.state.container = Container(settings, messenger)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client, messenger
    await app.state.container.close()


async def last_workout(client: AsyncClient, auth: dict[str, str]) -> int:
    found = await client.get("/api/history", headers=auth)
    assert found.status_code == 200
    return int(found.json()[0]["id"])


async def test_a_change_of_progress_is_told_in_the_bot_and_after_the_workout(
    spoken: tuple[AsyncClient, FakeMessenger], make_init_data: InitDataFactory
) -> None:
    client, messenger = spoken
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    for weeks in range(14, 0, -1):
        await do(client, auth, bench, TODAY - timedelta(weeks=weeks), 40)
    # Heavier and heavier workouts: at some point the status leaves "plateau".
    found_change = None
    for step in range(1, 7):
        quiet = len(messenger.reminders)
        await do(client, auth, bench, TODAY - timedelta(days=7 - step), 40 + 10 * step)
        workout = await last_workout(client, auth)
        found = await client.get(f"/api/workouts/{workout}/progress-changes", headers=auth)
        assert found.status_code == 200
        if found.json():
            found_change = (found.json(), messenger.reminders[quiet:])
            break
    assert found_change is not None
    [change], sent = found_change
    assert change["exercise_id"] == bench
    assert change["before"] != change["after"]
    assert len(sent) == 1
    assert "Прогресс после тренировки" in sent[0][1]
    assert change["name"] in sent[0][1]


async def test_the_message_can_be_turned_off(
    spoken: tuple[AsyncClient, FakeMessenger], make_init_data: InitDataFactory
) -> None:
    client, messenger = spoken
    auth = headers(make_init_data)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    await client.put(
        "/api/coach-settings", json={**coach, "progress_messages": False}, headers=auth
    )
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    for weeks in range(14, 0, -1):
        await do(client, auth, bench, TODAY - timedelta(weeks=weeks), 40)
    await do(client, auth, bench, TODAY, 60)
    assert messenger.reminders == []


async def test_a_newcomer_hears_after_the_first_and_the_second_workout(
    spoken: tuple[AsyncClient, FakeMessenger], make_init_data: InitDataFactory
) -> None:
    client, messenger = spoken
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY - timedelta(days=3), 40)
    assert [r for r in messenger.reminders if "точка отсчёта" in r[1]]
    await do(client, auth, bench, TODAY, 42.5)
    assert [r for r in messenger.reminders if "Вторая тренировка" in r[1]]
    await do(client, auth, bench, TODAY, 45)
    assert len(messenger.reminders) == 2
