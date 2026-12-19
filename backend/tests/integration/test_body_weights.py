from datetime import date, timedelta

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import exercise_ids, headers, new_set


async def test_weighings_keep_a_day_once_and_feed_the_profile(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    today = date.today()
    assert (await client.get("/api/me/weights", headers=auth)).json() == []

    old = {"kg": 80.5, "today": today.isoformat(), "weighed_on": (today - timedelta(7)).isoformat()}
    assert (await client.post("/api/me/weights", json=old, headers=auth)).status_code == 200
    await client.post(
        "/api/me/weights", json={"kg": 79.0, "today": today.isoformat()}, headers=auth
    )
    rows = (
        await client.post(
            "/api/me/weights", json={"kg": 78.4, "today": today.isoformat()}, headers=auth
        )
    ).json()

    assert [row["kg"] for row in rows] == [80.5, 78.4]  # the same day is replaced
    profile = (await client.get("/api/profile", headers=auth)).json()
    assert profile["body_weight"] == 78.4

    removed = await client.delete(f"/api/me/weights/{rows[1]['id']}", headers=auth)
    assert [row["kg"] for row in removed.json()] == [80.5]
    assert (await client.get("/api/profile", headers=auth)).json()["body_weight"] == 80.5
    assert (await client.delete("/api/me/weights/999999", headers=auth)).status_code == 404


async def test_a_weighing_is_never_in_the_future_and_has_sane_bounds(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    today = date.today()
    future = {
        "kg": 70,
        "today": today.isoformat(),
        "weighed_on": (today + timedelta(3)).isoformat(),
    }
    rows = (await client.post("/api/me/weights", json=future, headers=auth)).json()
    assert rows[0]["weighed_on"] == today.isoformat()

    bad = await client.post(
        "/api/me/weights", json={"kg": 5, "today": today.isoformat()}, headers=auth
    )
    assert bad.status_code == 422


async def test_today_suggests_a_weighing_after_a_week(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    today = date.today()
    # nobody is nagged before the first workout
    first = (
        await client.get("/api/today", params={"today": today.isoformat()}, headers=auth)
    ).json()
    assert first["weigh_in_due"] is False

    workout = (
        await client.post("/api/workouts", json={"today": today.isoformat()}, headers=auth)
    ).json()
    squat = (await exercise_ids(client, auth, "присед"))[0]
    added = await client.post(
        f"/api/workouts/{workout['id']}/exercises", json={"exercise_id": squat}, headers=auth
    )
    url = f"/api/workouts/{workout['id']}/exercises/{added.json()['exercises'][0]['id']}/sets"
    await client.post(url, json=new_set(), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    # Not at once: the user first gets used to the app.
    fresh = (
        await client.get("/api/today", params={"today": today.isoformat()}, headers=auth)
    ).json()
    assert fresh["weigh_in_due"] is False
    await database.execute("UPDATE users SET created_at = now() - interval '8 days'")
    due = (await client.get("/api/today", params={"today": today.isoformat()}, headers=auth)).json()
    assert due["weigh_in_due"] is True

    await client.post("/api/me/weights", json={"kg": 80, "today": today.isoformat()}, headers=auth)
    done = (
        await client.get("/api/today", params={"today": today.isoformat()}, headers=auth)
    ).json()
    assert done["weigh_in_due"] is False
