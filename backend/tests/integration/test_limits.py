from datetime import date, timedelta

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import OTHER_ID, InitDataFactory
from tests.integration.test_workouts import TODAY, Json, exercise_ids, headers, new_set

LATER = (date.fromisoformat(TODAY) + timedelta(days=14)).isoformat()


async def make_program(
    client: AsyncClient, auth: dict[str, str], *queries: str
) -> tuple[int, list[int]]:
    ids = [(await exercise_ids(client, auth, query))[0] for query in queries]
    plan = {
        "scheme": "straight",
        "progression": "reps",
        "sets": 3,
        "reps_low": 8,
        "reps_high": 12,
        "rest_seconds": None,
    }
    body = {
        "name": "Моя",
        "schedule": "rotation",
        "days": [
            {
                "id": None,
                "name": "День",
                "weekdays": [],
                "exercises": [{"exercise_id": i, **plan} for i in ids],
            }
        ],
    }
    created = await client.post("/api/programs", json=body, headers=auth)
    assert created.status_code < 300, created.text
    return created.json()["days"][0]["id"], ids


async def train(client: AsyncClient, auth: dict[str, str], day: int, on: str) -> Json:
    """A finished workout in which every set reached the top of the range."""
    workout = (
        await client.post("/api/workouts", json={"today": on, "day_id": day}, headers=auth)
    ).json()
    for item in workout["exercises"]:
        url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"
        for _ in range(3):
            await client.post(url, json=new_set(60, 12, rest=False), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    return dict(workout)


async def today(client: AsyncClient, auth: dict[str, str], on: str = TODAY, **params: str) -> Json:
    found = await client.get("/api/today", params={"today": on, **params}, headers=auth)
    return dict(found.json())


def row(data: Json, exercise_id: int) -> Json:
    return dict(next(e for e in data["day"]["exercises"] if e["exercise_id"] == exercise_id))


async def report(client: AsyncClient, auth: dict[str, str], **body: object) -> None:
    sent = await client.post("/api/limits", json={"today": TODAY, **body}, headers=auth)
    assert sent.status_code == 204, sent.text


async def test_pain_holds_the_weight_until_it_is_gone(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    day, (bench,) = await make_program(client, auth, "жим штанги лёжа")
    await train(client, auth, day, TODAY)
    assert row(await today(client, auth), bench)["suggestion"]["weight"] > 60

    await report(client, auth, area="shoulder", exercise_id=bench)
    held = row(await today(client, auth), bench)
    assert held["suggestion"]["main"] == "pain_hold"
    assert held["suggestion"]["weight"] == 60
    assert held["suggestion"]["options"] == []
    assert held["pain"] | {"id": None} == {"area": "shoulder", "since": TODAY, "id": None}
    assert not held["record_close"]

    [limit] = (await client.get("/api/limits", headers=auth)).json()
    assert (await today(client, auth))["limit_questions"] == []
    asked = (await today(client, auth, LATER))["limit_questions"]
    assert [q["id"] for q in asked] == [limit["id"]]

    url = f"/api/limits/{limit['id']}/answer"
    other = headers(make_init_data, OTHER_ID)
    foreign = await client.post(url, json={"answer": "gone", "today": LATER}, headers=other)
    assert foreign.status_code == 404
    await client.post(url, json={"answer": "still", "today": LATER}, headers=auth)
    assert (await today(client, auth, LATER))["limit_questions"] == []
    await client.post(url, json={"answer": "gone", "today": LATER}, headers=auth)
    assert (await client.get("/api/limits", headers=auth)).json() == []
    free = row(await today(client, auth), bench)
    assert free["pain"] is None and free["suggestion"]["weight"] > 60


async def test_pain_in_a_workout_is_marked_and_can_stop_the_exercise(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    day, (bench,) = await make_program(client, auth, "жим штанги лёжа")
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": day}, headers=auth)
    ).json()
    item = workout["exercises"][0]
    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}"
    await client.post(f"{url}/sets", json=new_set(60, 10), headers=auth)
    await report(client, auth, area="shoulder", exercise_id=bench, workout_id=workout["id"])

    found = (await client.get(f"/api/workouts/{workout['id']}", headers=auth)).json()
    marked = found["exercises"][0]
    assert marked["pain"] | {"id": None} == {"area": "shoulder", "since": TODAY, "id": None}
    assert marked["pain_today"] is True
    assert marked["lighter_weight"] == 50
    assert marked["adjustment"] is None
    assert await database.fetchval("SELECT pain_area FROM workout_exercises") == "shoulder"

    stopped = (await client.post(f"{url}/stop", headers=auth)).json()
    assert stopped["exercises"][0]["planned"] == []
    assert len(stopped["exercises"][0]["sets"]) == 1


async def test_replacements_for_a_sore_shoulder(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    day, _ = await make_program(client, auth, "жим штанги стоя")
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": day}, headers=auth)
    ).json()
    item = workout["exercises"][0]
    slug = "SELECT slug FROM exercises WHERE id = $1"
    assert await database.fetchval(slug, item["exercise_id"]) == "ohp"
    await report(client, auth, area="shoulder", exercise_id=item["exercise_id"])

    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/replacements"
    offered = (await client.get(url, headers=auth)).json()
    slugs = [await database.fetchval(slug, e["id"]) for e in offered]
    assert slugs[0] == "incline-bench-press"
    assert slugs[3] == "machine-shoulder-press"
    assert not {"ohp", "upright-row", "db-lateral-raise"} & set(slugs[:3])


async def test_replacements_can_be_limited_to_dumbbells(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    day, _ = await make_program(client, auth, "жим штанги лёжа")
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": day}, headers=auth)
    ).json()
    item = workout["exercises"][0]
    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/replacements"

    offered = (await client.get(url, params={"equipment": "dumbbell"}, headers=auth)).json()
    equipment = "SELECT equipment FROM exercises WHERE id = $1"
    assert offered
    assert {await database.fetchval(equipment, e["id"]) for e in offered} == {"dumbbell"}


async def test_an_area_from_the_pause_question_holds_only_its_exercises(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    day, (squat, press) = await make_program(client, auth, "присед", "жим штанги стоя")
    await train(client, auth, day, "2026-11-20")
    await report(client, auth, area="shoulder")

    seen = await today(client, auth, break_reason="injury")
    assert row(seen, press)["suggestion"]["main"] == "pain_hold"
    assert row(seen, squat)["pain"] is None
    codes = {r["code"] for r in row(seen, squat)["suggestion"]["reasons"]}
    assert not codes & {"pain_hold", "injury_warning", "short_injury"}


async def test_caution_notes_and_whats_new(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    day, (bench,) = await make_program(client, auth, "жим штанги лёжа")
    assert (await today(client, auth))["whats_new"] is False  # nothing was done before
    await train(client, auth, day, TODAY)
    assert (await today(client, auth))["whats_new"] is True

    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    coach.update(cautions=["shoulder"], seen_whats_new=True)
    await client.put("/api/coach-settings", json=coach, headers=auth)
    data = await today(client, auth)
    assert data["whats_new"] is False
    assert row(data, bench)["caution_note"] == "bench"
    assert row(data, bench)["pain"] is None
