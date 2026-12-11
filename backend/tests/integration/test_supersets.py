from datetime import datetime

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import TODAY, Json, exercise_ids, headers, new_set


async def start_pair(client: AsyncClient, auth: dict[str, str]) -> Json:
    workout = (await client.post("/api/workouts", json={"today": TODAY}, headers=auth)).json()
    for query in ("подъём штанги на бицепс", "разгибание на блоке"):
        exercise = (await exercise_ids(client, auth, query))[0]
        url = f"/api/workouts/{workout['id']}/exercises"
        workout = (await client.post(url, json={"exercise_id": exercise}, headers=auth)).json()
    first = workout["exercises"][0]["id"]
    paired = await client.patch(
        f"/api/workouts/{workout['id']}/exercises/{first}",
        json={"superset_with_next": True},
        headers=auth,
    )
    assert paired.status_code == 200
    result: Json = paired.json()
    return result


def sets_url(workout: Json, position: int) -> str:
    return f"/api/workouts/{workout['id']}/exercises/{workout['exercises'][position]['id']}/sets"


async def test_the_rest_comes_after_the_second_of_a_pair(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    assert [e["superset"]["position"] for e in workout["exercises"]] == [1, 2]

    first = (await client.post(sets_url(workout, 0), json=new_set(), headers=auth)).json()
    assert first["rest"] is None
    assert await database.fetchval("SELECT count(*) FROM rest_messages") == 0

    second = (await client.post(sets_url(workout, 1), json=new_set(), headers=auth)).json()
    assert second["rest"]["seconds"] == 120
    fire_at: datetime = await database.fetchval("SELECT fire_at FROM rest_messages")
    assert fire_at == datetime.fromisoformat(second["rest"]["ends_at"])

    # The buttons change only the running rest, not the pair's default.
    await client.post("/api/rest/adjust", json={"delta": 30}, headers=auth)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    assert coach["pair_rest_seconds"] == 120


async def test_splitting_a_pair_clears_both(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    second = workout["exercises"][1]["id"]
    split = await client.patch(
        f"/api/workouts/{workout['id']}/exercises/{second}",
        json={"superset_with_next": False},
        headers=auth,
    )
    assert [e["superset"] for e in split.json()["exercises"]] == [None, None]
    grouped = "SELECT count(*) FROM workout_exercises WHERE superset_group IS NOT NULL"
    assert await database.fetchval(grouped) == 0


async def test_a_program_pair_goes_into_the_workout(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    items = []
    for query in ("подъём штанги на бицепс", "разгибание на блоке"):
        items.append(
            {
                "exercise_id": (await exercise_ids(client, auth, query))[0],
                "scheme": "straight",
                "sets": 3,
                "reps_low": 8,
                "reps_high": 12,
                "rest_seconds": None,
                "superset_group": 1,
            }
        )
    day = {"id": None, "name": "Руки", "weekdays": [], "exercises": items}
    program = await client.post(
        "/api/programs",
        json={"name": "П", "schedule": "rotation", "days": [day]},
        headers=auth,
    )
    saved = program.json()["days"][0]
    assert [e["superset_group"] for e in saved["exercises"]] == [1, 1]
    workout = await client.post(
        "/api/workouts", json={"today": TODAY, "day_id": saved["id"]}, headers=auth
    )
    assert [e["superset"]["position"] for e in workout.json()["exercises"]] == [1, 2]
