from datetime import date, timedelta
from typing import Any

from httpx import AsyncClient

from tests.integration.conftest import OTHER_ID, InitDataFactory
from tests.integration.test_workouts import exercise_ids, headers, new_set

TODAY = date.today()
MONDAY = TODAY - timedelta(days=TODAY.weekday())


async def do(
    client: AsyncClient, auth: dict[str, str], exercise: int, day: date, weight: float
) -> None:
    workout = (
        await client.post("/api/workouts", json={"today": day.isoformat()}, headers=auth)
    ).json()
    added = await client.post(
        f"/api/workouts/{workout['id']}/exercises",
        json={"exercise_id": exercise},
        headers=auth,
    )
    item = added.json()["exercises"][0]
    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"
    await client.post(url, json=new_set(weight, 8), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)


async def overview(client: AsyncClient, auth: dict[str, str]) -> dict[str, Any]:
    found = await client.get("/api/progress", params={"today": TODAY.isoformat()}, headers=auth)
    assert found.status_code == 200
    body: dict[str, Any] = found.json()
    return body


async def test_a_newcomer_sees_empty_weeks(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    body = await overview(client, headers(make_init_data))
    assert body["exercises"] == []
    assert [w["workouts"] for w in body["weeks"]] == [0] * 8
    assert body["weeks"][-1]["start"] == MONDAY.isoformat()


async def test_the_last_eight_weeks_by_exercise(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    squat = (await exercise_ids(client, auth, "присед"))[0]
    await do(client, auth, squat, MONDAY - timedelta(weeks=9), 60)
    for weeks in range(14, -1, -1):
        await do(client, auth, bench, TODAY - timedelta(weeks=weeks), 40 if weeks > 2 else 45)

    body = await overview(client, auth)
    assert [w["workouts"] for w in body["weeks"]] == [1] * 8
    [row] = body["exercises"]
    assert row["exercise_id"] == bench
    assert row["status"] == "growing"
    assert (row["before"]["weight"], row["before"]["reps"]) == (40, 8)
    assert (row["after"]["weight"], row["after"]["reps"]) == (45, 8)

    other = await overview(client, headers(make_init_data, OTHER_ID))
    assert other["exercises"] == []


async def test_one_workout_is_too_little_to_compare(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY, 40)
    [row] = (await overview(client, auth))["exercises"]
    assert row["status"] == "low_data"
    assert row["before"] is None
    assert row["after"]["weight"] == 40


async def test_the_accent_colour_is_saved(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    assert coach["accent"] == "orange"
    saved = await client.put("/api/coach-settings", json=coach | {"accent": "blue"}, headers=auth)
    assert saved.status_code == 204
    assert (await client.get("/api/coach-settings", headers=auth)).json()["accent"] == "blue"
    wrong = await client.put("/api/coach-settings", json=coach | {"accent": "red"}, headers=auth)
    assert wrong.status_code == 422


async def test_a_stuck_exercise_says_since_when(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    # A light first workout, then the same weight for months: stuck, not "30 kg -> 40 kg".
    for weeks in range(14, -1, -1):
        await do(client, auth, bench, TODAY - timedelta(weeks=weeks), 30 if weeks == 14 else 40)

    [row] = (await overview(client, auth))["exercises"]
    assert row["status"] == "plateau"
    assert row["since"] == (TODAY - timedelta(weeks=12)).isoformat()
    assert row["before"]["weight"] == 40
    assert row["after"]["weight"] == 40


async def test_the_verdict_explains_itself(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    for weeks in range(13, -1, -1):
        await do(client, auth, bench, TODAY - timedelta(weeks=weeks, days=1), 60)
    url = f"/api/exercises/{bench}/why"
    params = {"today": TODAY.isoformat()}

    found = (await client.get(url, params=params, headers=auth)).json()
    assert (found["status"], found["workouts"], found["actions"]) == ("plateau", 14, True)
    assert found["then"]["day"] == (TODAY - timedelta(weeks=13, days=1)).isoformat()
    assert (found["then"]["level"], found["now"]["level"], found["needed"]) == (76, 76, 79.8)
    assert [w["latest"] for w in found["compared"]] == [False, True, True, True, True]
    assert found["compared"][-1]["sets"] == [
        {"type": "work", "weight": 60, "reps": 8, "role": "best"}
    ]
    assert [(g["weight"], g["reps"], g["workouts"], g["becomes"]) for g in found["goals"]] == [
        (60, 10, 2, "growing"),
        (62.5, 9, 2, "growing"),
    ]

    # A long pause: nothing is claimed, and nothing is promised.
    later = {"today": (TODAY + timedelta(days=60)).isoformat()}
    away = (await client.get(url, params=later, headers=auth)).json()
    assert (away["status"], away["low_data"]) == ("low_data", "away")
    assert away["goals"] == [] and not away["actions"]

    other = await client.get(url, params=params, headers=headers(make_init_data, OTHER_ID))
    assert other.status_code == 200 and other.json()["compared"] == []
