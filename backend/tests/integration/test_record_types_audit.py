"""Every way of recording a set goes through the whole life of a workout and every screen."""

from datetime import date
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_programs import day, exercise_id, item, program
from tests.integration.test_workouts import headers, new_set

TODAY = date.today().isoformat()

OWN = {
    "primary_muscles": ["abs"],
    "secondary_muscles": [],
    "equipment": "bodyweight",
    "movement_type": "abs",
    "is_compound": False,
    "weight_type": "added",
}
# the kind -> the sets written and what the screens must say about them
KINDS: dict[str, list[dict[str, Any]]] = {
    "reps": [new_set(0, 20), new_set(0, 18)],
    "flex": [new_set(0, 15), new_set(0, 45, timed=True)],
    "time": [new_set(0, 60)],
    "cardio": [new_set(0, 1200, distance_km=3.5)],
}


@pytest.mark.parametrize("kind", list(KINDS))
async def test_a_workout_with_an_exercise_without_weight_lives_through_every_screen(
    client: AsyncClient, make_init_data: InitDataFactory, kind: str
) -> None:
    auth = headers(make_init_data)
    bench = await exercise_id(client, auth, "жим штанги лежа")
    created = await client.post(
        "/api/exercises",
        json={**OWN, "name": f"Моё {kind}", "record_type": kind},
        headers=auth,
    )
    own = created.json()["id"]
    body = program(day("А", item(bench), item(own, custom=False)))
    day_id = (await client.post("/api/programs", json=body, headers=auth)).json()["days"][0]["id"]

    # the home screen before: no weight advice, no goal nobody set
    today = (await client.get("/api/today", params={"today": TODAY}, headers=auth)).json()
    row = next(r for r in today["day"]["exercises"] if r["exercise_id"] == own)
    assert row["record_type"] == kind
    assert row["suggestion"]["weight"] is None and row["suggestion"]["reps_low"] == 0
    assert row["record_close"] is False and row["stall"] is None and row["pain"] is None

    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": day_id}, headers=auth)
    ).json()
    url = f"/api/workouts/{workout['id']}"
    mine = next(e for e in workout["exercises"] if e["exercise_id"] == own)
    assert mine["plan"]["reps_low"] == 0 and mine["suggestion"] is None
    assert mine["planned"] == [] and mine["adjustment"] is None

    for values in KINDS[kind]:
        response = await client.post(
            f"{url}/exercises/{mine['id']}/sets", json=values, headers=auth
        )
        assert response.status_code == 200, response.text
        logged = next(e for e in response.json()["exercises"] if e["exercise_id"] == own)
        assert all(s["record"] is None for s in logged["sets"])  # no cups, no records
        assert logged["suggestion"] is None and logged["planned"] == []

    # one weighted set too, so the workout is not only without weight
    weighted = next(e for e in workout["exercises"] if e["exercise_id"] == bench)
    await client.post(f"{url}/exercises/{weighted['id']}/sets", json=new_set(60, 8), headers=auth)

    finished = await client.post(f"{url}/finish", headers=auth)
    assert finished.status_code == 200
    details = {"feeling": 4, "felt_easier": None, "note": None, "break_reason": None}
    assert (await client.put(url, json=details, headers=auth)).status_code in (200, 204)

    pages = [
        url,
        "/api/workouts/current",
        "/api/history",
        "/api/progress/history",
        "/api/progress/muscles",
        "/api/progress/overview",
        f"/api/exercises/{own}",
        f"/api/exercises/{own}/graph",
        f"/api/exercises/{own}/why",
        "/api/export",
    ]
    for page in pages:
        response = await client.get(page, params={"today": TODAY}, headers=auth)
        assert response.status_code in (200, 404, 405), (page, response.status_code)
    for page in ("/api/progress", "/api/today"):
        response = await client.get(page, params={"today": TODAY}, headers=auth)
        assert response.status_code == 200, (page, response.text)

    # nothing of it is advised, counted as a record or shown in the progress of weights
    card = (await client.get(f"/api/exercises/{own}", headers=auth)).json()
    assert card["best_weight"] is None and card["working_weight"] is None
    progress = (await client.get("/api/progress", params={"today": TODAY}, headers=auth)).json()
    assert own not in [row.get("exercise_id") for row in progress.get("exercises", [])]
    history = (await client.get("/api/history", headers=auth)).json()
    assert history, "the workout is in the history"
