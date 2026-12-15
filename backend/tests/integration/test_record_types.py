from datetime import date

from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import headers, new_set

RUN = {
    "name": "Моя пробежка",
    "primary_muscles": ["quadriceps"],
    "secondary_muscles": [],
    "equipment": "other",
    "movement_type": "other",
    "is_compound": False,
    "weight_type": "total",
    "record_type": "cardio",
    "has_distance": True,
}


async def test_a_cardio_workout_is_written_down_and_nothing_is_advised(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    created = await client.post("/api/exercises", json=RUN, headers=auth)
    assert created.status_code == 201
    run = created.json()["id"]

    workout = (
        await client.post("/api/workouts", json={"today": date.today().isoformat()}, headers=auth)
    ).json()
    added = await client.post(
        f"/api/workouts/{workout['id']}/exercises", json={"exercise_id": run}, headers=auth
    )
    item = added.json()["exercises"][0]
    assert item["record_type"] == "cardio"
    assert item["suggestion"] is None and item["planned"] == []

    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"
    body = new_set(0, 1500, distance_km=4.25)
    logged = await client.post(url, json=body, headers=auth)
    assert logged.status_code == 200
    saved = logged.json()["exercises"][0]["sets"][0]
    assert (saved["reps"], saved["distance_km"], saved["record"]) == (1500, 4.25, None)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)

    # The exercise card, the lists and the home screen still open and show no advice.
    card = await client.get(f"/api/exercises/{run}", headers=auth)
    assert card.status_code == 200
    assert card.json()["record_type"] == "cardio"
    assert card.json()["history"][0]["sets"][0]["distance_km"] == 4.25
    assert card.json()["best_weight"] is None
    today = date.today().isoformat()
    assert (
        await client.get("/api/progress", params={"today": today}, headers=auth)
    ).status_code == 200
    assert (
        await client.get("/api/today", params={"today": today}, headers=auth)
    ).status_code == 200
    assert (await client.get("/api/history", headers=auth)).status_code == 200


async def test_reps_only_and_reps_or_time_exercises_keep_what_a_set_was(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    today = date.today().isoformat()
    workout = (await client.post("/api/workouts", json={"today": today}, headers=auth)).json()

    for index, kind in enumerate(["reps", "flex"]):
        body = {**RUN, "name": f"Мой пресс {kind}", "record_type": kind, "weight_type": "added"}
        created = await client.post("/api/exercises", json=body, headers=auth)
        assert created.status_code == 201
        added = await client.post(
            f"/api/workouts/{workout['id']}/exercises",
            json={"exercise_id": created.json()["id"]},
            headers=auth,
        )
        item = added.json()["exercises"][index]
        assert item["record_type"] == kind
        assert item["suggestion"] is None and item["planned"] == []
        # No program set a goal, so there is none: 8-12 would mean nothing for these.
        assert item["plan"]["reps_low"] == 0 and item["plan"]["reps_high"] == 0

        url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"
        by_reps = await client.post(url, json=new_set(0, 15), headers=auth)
        by_time = await client.post(url, json=new_set(0, 45, timed=True), headers=auth)
        assert by_reps.status_code == 200 and by_time.status_code == 200
        sets = by_time.json()["exercises"][index]["sets"]
        assert [(s["reps"], s["timed"]) for s in sets] == [(15, False), (45, True)]

    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    for path in ("/api/history", "/api/today", "/api/progress"):
        response = await client.get(path, params={"today": today}, headers=auth)
        assert response.status_code == 200
