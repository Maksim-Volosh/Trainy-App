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
