import asyncio
from datetime import date, timedelta
from typing import Any

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import exercise_ids, headers

TODAY = date.today()


async def path(client: AsyncClient, auth: dict[str, str]) -> dict[str, Any] | None:
    found = await client.get("/api/me/path", params={"today": TODAY.isoformat()}, headers=auth)
    assert found.status_code == 200
    body: dict[str, Any] | None = found.json()
    return body


def states(body: dict[str, Any]) -> dict[str, str]:
    return {s["id"]: s["state"] for s in body["steps"]}


async def onboarded(client: AsyncClient, auth: dict[str, str]) -> None:
    answers = {"experience": "beginner", "body_weight": 70, "onboarded": True}
    assert (await client.put("/api/profile", json=answers, headers=auth)).status_code == 204


async def test_a_newcomer_sees_the_path_with_the_start_already_ticked(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)

    first = await path(client, auth)
    assert first is not None and first["intro"] and first["news"] == []
    assert states(first)["hello"] == "done" and states(first)["profile"] == "done"
    assert first["next_id"] == "program" and first["total"] == 10

    again = await path(client, auth)
    assert again is not None and not again["intro"]


async def test_two_first_views_at_once_make_one_start(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)

    views = await asyncio.gather(*(path(client, auth) for _ in range(4)))

    assert sum(1 for v in views if v is not None and v["intro"]) == 1


async def test_what_the_user_does_moves_the_path_and_news_are_told_once(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)
    await path(client, auth)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY, 40)

    body = await path(client, auth)
    assert body is not None and states(body)["first_workout"] == "done"
    assert "first_workout" in body["news"] and body["workouts_to_review"] == 5

    ack = {"news": body["news"], "celebrated": []}
    assert (await client.post("/api/me/path/ack", json=ack, headers=auth)).status_code == 204
    told = await path(client, auth)
    assert told is not None and told["news"] == []


async def test_a_step_is_put_off_brought_back_and_the_card_is_hidden(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)
    await path(client, auth)

    step = {"step": "program"}
    await client.post("/api/me/path/skip", json=step, headers=auth)
    body = await path(client, auth)
    assert body is not None and states(body)["program"] == "skipped"
    assert body["next_id"] == "first_workout"

    await client.post("/api/me/path/unskip", json=step, headers=auth)
    body = await path(client, auth)
    assert body is not None and states(body)["program"] == "next"

    # What is not a choice cannot be put off.
    await client.post("/api/me/path/skip", json={"step": "review"}, headers=auth)
    body = await path(client, auth)
    assert body is not None and states(body)["review"] == "ahead"

    await client.post("/api/me/path/hide", headers=auth)
    assert await path(client, auth) is None


async def test_starting_from_zero_and_the_icon_are_remembered(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)
    await path(client, auth)

    await client.post("/api/me/path/history-none", headers=auth)
    await client.post("/api/me/path/icon", json={"state": "added"}, headers=auth)
    await client.post("/api/me/path/icon", json={"state": "can"}, headers=auth)  # not taken back
    body = await path(client, auth)
    assert body is not None
    assert states(body)["history"] == "done" and states(body)["icon"] == "done"

    # Saving the coach settings does not make the app forget the path.
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    assert (await client.put("/api/coach-settings", json=coach, headers=auth)).status_code == 204
    after = await path(client, auth)
    assert after is not None and states(after)["history"] == "done"


async def test_someone_who_has_trained_a_while_gets_no_card(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    for days in range(6):
        await do(client, auth, bench, TODAY - timedelta(days=days), 40)

    assert await path(client, auth) is None
    assert await path(client, auth) is None


async def test_the_review_is_ready_at_once_for_someone_with_a_history(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await onboarded(client, auth)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    # Six workouts a week apart, none of them today: imported-like history is the same to the
    # engine, only the card cares that they were not done in the app after the card appeared.
    await path(client, auth)
    for weeks in range(1, 7):
        await do(client, auth, bench, TODAY - timedelta(weeks=weeks), 40 + weeks)

    body = await path(client, auth)
    assert body is not None and states(body)["review"] == "done"
    assert body["workouts_to_review"] == 0
