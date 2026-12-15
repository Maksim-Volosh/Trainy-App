from datetime import UTC, date, datetime, timedelta

from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from tests.integration.conftest import InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import FakeMessenger, exercise_ids, headers

TODAY = date.today()
EVENING = datetime(TODAY.year, TODAY.month, TODAY.day, 18, 30, tzinfo=UTC)


async def remind(settings: Settings, messenger: FakeMessenger, now: datetime = EVENING) -> int:
    container = Container(settings, messenger)
    async with container.request_scope() as scope:
        sent = await scope.send_reminders().execute(now, "https://example.test")
    await container.close()
    return sent


async def turn_on(client: AsyncClient, auth: dict[str, str], hour: int = 18) -> None:
    body = (await client.get("/api/coach-settings", headers=auth)).json()
    body |= {"reminder": True, "reminder_hour": hour, "timezone": "UTC"}
    assert (await client.put("/api/coach-settings", json=body, headers=auth)).status_code == 204


async def test_the_reminder_settings_are_saved_and_a_bad_zone_is_dropped(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    first = (await client.get("/api/coach-settings", headers=auth)).json()
    assert (first["reminder"], first["reminder_hour"], first["timezone"]) == (False, 18, None)
    await turn_on(client, auth, 7)
    saved = (await client.get("/api/coach-settings", headers=auth)).json()
    assert (saved["reminder"], saved["reminder_hour"], saved["timezone"]) == (True, 7, "UTC")
    saved |= {"timezone": "Nowhere/Land"}
    await client.put("/api/coach-settings", json=saved, headers=auth)
    assert (await client.get("/api/coach-settings", headers=auth)).json()["timezone"] is None


async def test_one_reminder_a_day_after_a_few_days_without_a_workout(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY - timedelta(days=4), 40)
    messenger = FakeMessenger()

    assert await remind(settings, messenger) == 0  # not asked for yet
    await turn_on(client, auth)
    assert await remind(settings, messenger, EVENING.replace(hour=9)) == 0  # too early
    assert await remind(settings, messenger) == 1
    assert messenger.reminders[0][2] == "https://example.test"
    assert await remind(settings, messenger) == 0  # once a day

    # Saving the settings again does not make the bot forget what it has sent.
    await turn_on(client, auth)
    assert await remind(settings, messenger) == 0
    assert len(messenger.reminders) == 1
