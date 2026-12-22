import asyncio
from datetime import UTC, date, datetime, timedelta

from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.domain.services.weekly_summary import week_start
from tests.integration.conftest import InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import FakeMessenger, exercise_ids, headers

TODAY = date.today()
SUNDAY = TODAY - timedelta(days=(TODAY.isoweekday() % 7))
EVENING = datetime(SUNDAY.year, SUNDAY.month, SUNDAY.day, 19, 30, tzinfo=UTC)


async def summarise(
    settings: Settings, messenger: FakeMessenger, now: datetime = EVENING, language: str = "ru"
) -> int:
    container = Container(settings, messenger)
    async with container.request_scope(language) as scope:
        sent = await scope.send_summaries().execute(now, "https://example.test", language)
    await container.close()
    return sent


async def set_up(client: AsyncClient, auth: dict[str, str], **changes: object) -> None:
    body = (await client.get("/api/coach-settings", headers=auth)).json()
    body |= {"timezone": "UTC", **changes}
    assert (await client.put("/api/coach-settings", json=body, headers=auth)).status_code == 204


async def test_the_summary_comes_on_by_default_once_a_week_and_can_be_switched_off(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, SUNDAY - timedelta(days=3), 40)
    first = (await client.get("/api/coach-settings", headers=auth)).json()
    assert (first["weekly_summary"], first["summary_day"], first["summary_hour"]) == (True, 7, 19)
    await set_up(client, auth)
    messenger = FakeMessenger()

    assert await summarise(settings, messenger, EVENING.replace(hour=9)) == 0  # too early
    assert await summarise(settings, messenger) == 1
    text = messenger.reminders[0][1]
    assert text.startswith("📅 <b>Итоги недели</b>") and "1 тренировка" in text
    assert messenger.reminders[0][2] == "https://example.test"
    assert await summarise(settings, messenger) == 0  # once a week

    # Saving the settings again does not make the bot forget that it has sent it.
    await set_up(client, auth)
    assert await summarise(settings, messenger) == 0

    # Next week: not sent when the user switched it off.
    await set_up(client, auth, weekly_summary=False)
    assert await summarise(settings, messenger, EVENING + timedelta(days=7)) == 0
    assert len(messenger.reminders) == 1


async def test_two_passes_at_once_send_it_only_once(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, SUNDAY - timedelta(days=2), 40)
    await set_up(client, auth)
    messenger = FakeMessenger()

    sent = await asyncio.gather(*(summarise(settings, messenger) for _ in range(4)))

    assert sum(sent) == 1
    assert len(messenger.reminders) == 1
    assert week_start(SUNDAY) == week_start(EVENING.date())


async def test_no_summary_for_a_week_without_workouts(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = headers(make_init_data)
    await set_up(client, auth)
    messenger = FakeMessenger()
    assert await summarise(settings, messenger) == 0
    assert messenger.reminders == []


async def test_a_user_who_never_saved_settings_gets_it_once_too(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, SUNDAY - timedelta(days=3), 40)
    messenger = FakeMessenger()

    assert await summarise(settings, messenger) == 1
    assert await summarise(settings, messenger) == 0
