"""The API calls of scripts/rollback_check.sh, run against a copy of the live database.

Usage: python scripts/rollback_scenario.py <experimental|main|back> <base url> <state file>
BOT_TOKEN and ROLLBACK_TELEGRAM_ID come from the environment.
"""

import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.init_data import sign_init_data

Json = dict[str, Any]


def call(client: httpx.Client, method: str, path: str, **kwargs: Any) -> Any:
    response = client.request(method, f"/api{path}", **kwargs)
    if not response.is_success:
        # Only the path and the code: the answers hold the owner's records.
        raise SystemExit(f"{method} /api{path} -> {response.status_code}")
    return response.json() if response.content else None


def experimental(client: httpx.Client) -> Json:
    today = date.today().isoformat()
    running = call(client, "GET", "/workouts/current")
    if running:
        call(client, "POST", f"/workouts/{running['id']}/finish")

    coach = call(client, "GET", "/coach-settings")
    coach.update(cautions=["shoulder"], seen_whats_new=True, accent="violet")
    call(client, "PUT", "/coach-settings", json=coach)

    day_id = None
    for program in call(client, "GET", "/programs"):
        if program["is_active"]:
            days = call(client, "GET", f"/programs/{program['id']}")["days"]
            day_id = days[0]["id"] if days and days[0]["exercises"] else None
    # Short of time: the day is cut, and one exercise left out is brought back.
    start = {"today": today, "day_id": day_id, "minutes": 20}
    workout = call(client, "POST", "/workouts", json=start)
    if workout["removed"]:
        workout = call(
            client,
            "POST",
            f"/workouts/{workout['id']}/exercises/restore",
            json={"exercise_id": workout["removed"][0]["exercise_id"]},
        )
    if not workout["exercises"]:
        exercise = call(client, "GET", "/exercises", params={"q": "жим штанги лёжа"})[0]
        workout = call(
            client,
            "POST",
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"]},
        )
    item = workout["exercises"][0]
    for _ in range(3):
        call(
            client,
            "POST",
            f"/workouts/{workout['id']}/exercises/{item['id']}/sets",
            json={
                "client_key": uuid4().hex,
                "type": "work",
                "weight": 20,
                "reps": 10,
                "rest": False,
            },
        )
    call(
        client,
        "POST",
        "/limits",
        json={
            "area": "shoulder",
            "exercise_id": item["exercise_id"],
            "workout_id": workout["id"],
            "today": today,
        },
    )
    other = call(client, "GET", "/exercises", params={"q": "разгибание на блоке"})[0]
    workout = call(
        client,
        "POST",
        f"/workouts/{workout['id']}/exercises",
        json={"exercise_id": other["id"]},
    )
    pair = f"/workouts/{workout['id']}/exercises/{workout['exercises'][0]['id']}"
    call(client, "PATCH", pair, json={"superset_with_next": True})
    call(client, "POST", f"/workouts/{workout['id']}/finish")
    return {"workout_id": workout["id"], "exercise_id": item["exercise_id"], "coach": coach}


def main_version(client: httpx.Client, state: Json) -> None:
    call(client, "GET", "/today", params={"today": date.today().isoformat()})
    history = call(client, "GET", "/history")
    assert any(item["id"] == state["workout_id"] for item in history), "workout not listed"
    call(client, "GET", f"/workouts/{state['workout_id']}")
    call(client, "GET", f"/exercises/{state['exercise_id']}")
    profile = call(client, "GET", "/profile")
    settings = call(client, "GET", "/settings")
    call(client, "PUT", "/settings", json=settings)
    call(client, "PUT", "/profile", json=profile)


def back(client: httpx.Client, state: Json) -> None:
    assert call(client, "GET", "/coach-settings") == state["coach"], "coach settings lost"
    workout = call(client, "GET", f"/workouts/{state['workout_id']}")
    sets = [s for e in workout["exercises"] for s in e["sets"]]
    assert len(sets) >= 3, "sets lost"
    assert any(e["superset"] for e in workout["exercises"]), "superset lost"
    limits = call(client, "GET", "/limits")
    assert any(item["area"] == "shoulder" for item in limits), "limit lost"
    call(client, "GET", "/settings")
    call(client, "GET", "/profile")
    call(client, "GET", "/today", params={"today": date.today().isoformat()})


def run() -> None:
    phase, url, state_file = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    init_data = sign_init_data(
        os.environ["BOT_TOKEN"], int(os.environ["ROLLBACK_TELEGRAM_ID"]), "Rollback"
    )
    with httpx.Client(base_url=url, headers={"X-Init-Data": init_data}, timeout=30) as client:
        if phase == "experimental":
            state_file.write_text(json.dumps(experimental(client)))
        elif phase == "main":
            main_version(client, json.loads(state_file.read_text()))
        else:
            back(client, json.loads(state_file.read_text()))


run()
