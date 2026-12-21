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


async def test_a_newcomer_row_carries_the_count_and_the_starting_point(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY - timedelta(days=4), 40)
    await do(client, auth, bench, TODAY, 42.5)
    [row] = (await overview(client, auth))["exercises"]
    assert row["status"] == "low_data"
    assert row["sessions"] == 2
    assert (row["first"]["weight"], row["first"]["reps"]) == (40, 8)
    assert row["after"]["weight"] == 42.5


async def test_workouts_before_a_pause_do_not_count_towards_the_first_review(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    for days, weight in ((120, 40), (117, 42.5), (114, 45), (8, 35), (4, 37.5)):
        await do(client, auth, bench, TODAY - timedelta(days=days), weight)
    [row] = (await overview(client, auth))["exercises"]
    assert row["status"] == "low_data"
    assert row["sessions"] == 2
    assert row["first"]["weight"] == 35


async def test_the_accent_colour_is_saved(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    assert coach["accent"] == "blue"
    saved = await client.put("/api/coach-settings", json=coach | {"accent": "orange"}, headers=auth)
    assert saved.status_code == 204
    assert (await client.get("/api/coach-settings", headers=auth)).json()["accent"] == "orange"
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
    assert row["since"] == (TODAY - timedelta(weeks=13)).isoformat()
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
    assert (found["status"], found["workouts"], found["change"]) == ("plateau", 14, "replace")
    assert found["then"]["day"] == (TODAY - timedelta(weeks=6, days=1)).isoformat()
    assert (found["then"]["level"], found["now"]["level"]) == (76, 76)

    # A long pause: nothing is claimed, and nothing is advised.
    later = {"today": (TODAY + timedelta(days=60)).isoformat()}
    away = (await client.get(url, params=later, headers=auth)).json()
    assert (away["status"], away["low_data"]) == ("low_data", "away")
    assert away["change"] is None

    other = await client.get(url, params=params, headers=headers(make_init_data, OTHER_ID))
    assert other.status_code == 200 and other.json()["workouts"] == 0


async def test_muscle_progress_by_week(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    empty = await client.get(
        "/api/progress/muscles", params={"today": TODAY.isoformat()}, headers=auth
    )
    assert empty.status_code == 200
    assert len(empty.json()["weeks"]) == 8
    assert all(sum(m["sets"]) == 0 for m in empty.json()["muscles"])

    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY, 40)  # one set of 8 at 40 kg
    found = await client.get(
        "/api/progress/muscles", params={"today": TODAY.isoformat()}, headers=auth
    )
    chest = next(m for m in found.json()["muscles"] if m["muscle"] == "chest")
    assert chest["sets"][-1] == 1 and chest["load"][-1] == 320
    assert chest["sets_change"] is None
    assert chest["top"][0]["exercise_id"] == bench

    other = await client.get(
        "/api/progress/muscles",
        params={"today": TODAY.isoformat()},
        headers=headers(make_init_data, OTHER_ID),
    )
    assert all(sum(m["sets"]) == 0 for m in other.json()["muscles"])


async def test_history_insights_are_empty_for_a_newcomer_and_read_the_workouts(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    assert (await client.get("/api/progress/history", headers=auth)).json() is None
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    await do(client, auth, bench, TODAY, 60)
    body = (await client.get("/api/progress/history", headers=auth)).json()
    assert body["workouts"] == 1 and body["per_week"] == 1.0
    assert body["most"][0]["muscle"] == "chest"
