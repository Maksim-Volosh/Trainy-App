import asyncio
from datetime import UTC, date, datetime, timedelta

import asyncpg
from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.domain.entities.survey import SurveyReply
from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import FakeMessenger, exercise_ids, headers

FIRST = date.today() - timedelta(days=30)
NEXT_DAY = datetime(FIRST.year, FIRST.month, FIRST.day, 18, 30, tzinfo=UTC) + timedelta(days=1)
# Any weekday but the one of the weekly summary (Sunday).
if NEXT_DAY.isoweekday() == 7:
    FIRST -= timedelta(days=1)
    NEXT_DAY -= timedelta(days=1)


def own(settings: Settings) -> Settings:
    return settings.model_copy(update={"survey_start_on": date(2020, 1, 1)})


async def ask(settings: Settings, messenger: FakeMessenger, now: datetime = NEXT_DAY) -> int:
    container = Container(own(settings), messenger)
    async with container.request_scope() as scope:
        sent = await scope.send_survey().execute(now, "https://example.test")
    await container.close()
    return sent


async def choose(
    settings: Settings, touch: str, question: str, choice: str, now: datetime = NEXT_DAY
) -> SurveyReply | None:
    container = Container(own(settings), FakeMessenger())
    async with container.request_scope() as scope:
        reply = await scope.answer_survey().choose(ALLOWED_ID, touch, question, choice, now)
    await container.close()
    return reply


async def write(settings: Settings, text: str, now: datetime = NEXT_DAY) -> SurveyReply | None:
    container = Container(own(settings), FakeMessenger())
    async with container.request_scope() as scope:
        reply = await scope.answer_survey().write(ALLOWED_ID, text, now)
    await container.close()
    return reply


async def forward(settings: Settings, messenger: FakeMessenger, now: datetime = NEXT_DAY) -> int:
    container = Container(own(settings), messenger)
    async with container.request_scope() as scope:
        sent = await scope.send_survey_texts_to_owner().execute(now)
    await container.close()
    return sent


async def trained_once(client: AsyncClient, make_init_data: InitDataFactory) -> dict[str, str]:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, FIRST, 40)
    return auth


async def test_the_first_question_comes_once_the_day_after_the_first_workout(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    auth = await trained_once(client, make_init_data)
    messenger = FakeMessenger()

    assert await ask(settings, messenger, NEXT_DAY.replace(hour=9)) == 0  # too early
    assert await ask(settings, messenger, NEXT_DAY - timedelta(days=1)) == 0  # the day itself
    assert await ask(settings, messenger) == 1
    telegram_id, step = messenger.surveys[0]
    assert telegram_id == ALLOWED_ID
    assert step.buttons[0].data == "sv:t1:q1:clear" and step.buttons[-1].data.endswith(":off")
    assert await ask(settings, messenger) == 0  # once

    # Saving the settings does not make the bot forget what it has sent.
    body = (await client.get("/api/coach-settings", headers=auth)).json()
    assert (await client.put("/api/coach-settings", json=body, headers=auth)).status_code == 204
    assert await ask(settings, messenger) == 0
    assert len(messenger.surveys) == 1


async def test_two_passes_at_once_send_it_only_once(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    await trained_once(client, make_init_data)
    messenger = FakeMessenger()

    sent = await asyncio.gather(*(ask(settings, messenger) for _ in range(4)))

    assert sum(sent) == 1 and len(messenger.surveys) == 1


async def test_nobody_is_asked_who_began_before_the_start_of_the_survey(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    await trained_once(client, make_init_data)
    container = Container(
        settings.model_copy(update={"survey_start_on": date.today()}), FakeMessenger()
    )
    async with container.request_scope() as scope:
        assert await scope.send_survey().execute(NEXT_DAY, "") == 0
    await container.close()


async def test_a_button_and_then_words_are_saved_and_the_owner_is_told(
    client: AsyncClient,
    make_init_data: InitDataFactory,
    settings: Settings,
    database: asyncpg.Connection,
) -> None:
    await trained_once(client, make_init_data)

    reply = await choose(settings, "t1", "q1", "confused")
    assert reply is not None and reply.waits_for == "q1" and reply.chosen == "Кое-что запутало"
    assert await choose(settings, "t1", "q1", "confused") is None  # a second tap

    assert await write(settings, "  не понял, где вес  ") is not None
    assert await write(settings, "ещё слова") is None  # not waiting any more
    row = await database.fetchrow("SELECT choice, text FROM survey_answers")
    assert (row["choice"], row["text"]) == ("confused", "не понял, где вес")

    messenger = FakeMessenger()
    assert await forward(settings, messenger) == 1
    admin_id, text, _ = messenger.reminders[0]
    assert admin_id == ALLOWED_ID and "не понял, где вес" in text and "день 1" in text
    assert await forward(settings, messenger) == 0  # once


async def test_words_nobody_asked_for_are_ignored_and_old_waits_expire(
    client: AsyncClient,
    make_init_data: InitDataFactory,
    settings: Settings,
    database: asyncpg.Connection,
) -> None:
    await trained_once(client, make_init_data)
    assert await write(settings, "привет") is None

    await choose(settings, "t1", "q1", "awkward")
    assert await write(settings, "поздно", NEXT_DAY + timedelta(hours=25)) is None
    assert await database.fetchval("SELECT text FROM survey_answers") is None


async def test_words_of_the_one_phrase_question_come_without_a_button(
    client: AsyncClient,
    make_init_data: InitDataFactory,
    settings: Settings,
    database: asyncpg.Connection,
) -> None:
    await trained_once(client, make_init_data)

    first = await choose(settings, "t3", "q1", "very")
    assert first is not None and first.waits_for == "q2"
    after = await write(settings, "чтобы знать вес")
    assert after is not None and after.step.buttons[0].data.startswith("sv:t3:q3:")
    row = await database.fetchrow("SELECT choice, text FROM survey_answers WHERE question = 'q2'")
    assert (row["choice"], row["text"]) == (None, "чтобы знать вес")


async def test_stopping_the_survey_is_remembered(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    await trained_once(client, make_init_data)
    messenger = FakeMessenger()
    assert await ask(settings, messenger) == 1

    stop = await choose(settings, "t1", "q1", "off")
    assert stop is not None and stop.off
    assert await ask(settings, messenger, NEXT_DAY + timedelta(days=6)) == 0  # the week touch


async def test_an_unknown_button_changes_nothing(
    client: AsyncClient,
    make_init_data: InitDataFactory,
    settings: Settings,
    database: asyncpg.Connection,
) -> None:
    await trained_once(client, make_init_data)
    assert await choose(settings, "t9", "q1", "x") is None
    assert await choose(settings, "t1", "q1", "nonsense") is None
    assert await database.fetchval("SELECT count(*) FROM survey_answers") == 0


async def test_the_admin_sees_what_was_sent_and_answered(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    admin, user = headers(make_init_data), headers(make_init_data, OTHER_ID)
    await trained_once(client, make_init_data)
    messenger = FakeMessenger()
    await ask(settings, messenger)
    await choose(settings, "t1", "q1", "confused")
    await write(settings, "не понял")

    assert (await client.get("/api/admin/survey", headers=user)).status_code == 403
    found = (await client.get("/api/admin/survey?without_me=false", headers=admin)).json()
    first = found["touches"][1]
    assert (first["sent"], first["answered"]) == (1, 1)
    assert {"label": "Кое-что запутало", "count": 1} in found["questions"][1]["choices"]
    assert found["texts"][0]["text"] == "не понял"
    # The admin's own answers are left out, as in the rest of the statistics.
    mine = (await client.get("/api/admin/survey", headers=admin)).json()
    assert mine["touches"][1]["sent"] == 0 and mine["texts"] == []


async def test_someone_who_never_trained_is_asked_what_stopped_them_once(
    client: AsyncClient, make_init_data: InitDataFactory, settings: Settings
) -> None:
    await client.get("/api/me", headers=headers(make_init_data))
    joined = datetime.now(UTC) + timedelta(days=3, hours=1)
    evening = joined.replace(hour=18, minute=30)
    messenger = FakeMessenger()

    assert await ask(settings, messenger, evening - timedelta(days=1)) == 0
    assert await ask(settings, messenger, evening) == 1
    assert messenger.surveys[0][1].buttons[0].data == "sv:t0:q1:no_time"
    assert await ask(settings, messenger, evening) == 0
