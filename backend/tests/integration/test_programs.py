import asyncio
from datetime import date
from typing import Any

import asyncpg
import pytest
from httpx import AsyncClient

from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory


@pytest.fixture
def me(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(ALLOWED_ID)}


async def exercise_id(client: AsyncClient, headers: dict[str, str], name: str) -> int:
    response = await client.get("/api/exercises", params={"q": name}, headers=headers)
    return int(response.json()[0]["id"])


def item(exercise: int, **changes: Any) -> dict[str, Any]:
    plan = {"scheme": "straight", "sets": 3, "reps_low": 8, "reps_high": 12, "rest_seconds": None}
    return {"exercise_id": exercise} | plan | changes


def day(name: str, *exercises: dict[str, Any], day_id: int | None = None) -> dict[str, Any]:
    return {"id": day_id, "name": name, "weekdays": [], "exercises": list(exercises)}


def program(*days: dict[str, Any], name: str = "Фулбади") -> dict[str, Any]:
    return {"name": name, "schedule": "rotation", "days": list(days)}


async def create(
    client: AsyncClient, headers: dict[str, str], body: dict[str, Any]
) -> dict[str, Any]:
    response = await client.post("/api/programs", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def test_create_edit_and_keep_day_ids(client: AsyncClient, me: dict[str, str]) -> None:
    bench = await exercise_id(client, me, "жим штанги лежа")
    curl = await exercise_id(client, me, "Barbell Curl")
    created = await create(client, me, program(day("А", item(bench), item(curl)), day("Б")))
    assert created["is_active"] is True
    first, second = created["days"]
    assert [e["name"] for e in first["exercises"]] == ["Жим штанги лёжа", "Подъём штанги на бицепс"]

    # Reorder the days, drop one exercise and add a new day.
    body = program(
        day("Б", day_id=second["id"]),
        day("А2", item(curl, rest_seconds=90), day_id=first["id"]),
        day("В", item(bench, scheme="pyramid", reps_low=6, reps_high=10)),
    )
    updated = await client.put(f"/api/programs/{created['id']}", json=body, headers=me)

    days = updated.json()["days"]
    assert [d["name"] for d in days] == ["Б", "А2", "В"]
    assert [d["id"] for d in days[:2]] == [second["id"], first["id"]]
    assert [e["exercise_id"] for e in days[1]["exercises"]] == [curl]


async def test_only_one_program_is_active(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    ids = [(await create(client, me, program(name=name)))["id"] for name in ("1", "2", "3")]

    responses = await asyncio.gather(
        *(client.post(f"/api/programs/{i}/activate", headers=me) for i in ids * 3)
    )

    assert {r.status_code for r in responses} == {204}
    assert await database.fetchval("SELECT count(*) FROM programs WHERE is_active") == 1


async def test_programs_are_private(
    client: AsyncClient, me: dict[str, str], make_init_data: InitDataFactory
) -> None:
    other = {"X-Init-Data": make_init_data(OTHER_ID)}
    own: dict[str, Any] = {"name": "Моя тяга", "primary_muscles": ["lats"]}
    own["secondary_muscles"] = []
    own |= {"equipment": "cable", "movement_type": "vertical_pull"}
    own |= {"is_compound": True, "weight_type": "total"}
    mine = (await client.post("/api/exercises", json=own, headers=me)).json()["id"]
    created = await create(client, me, program(day("А", item(mine))))
    url = f"/api/programs/{created['id']}"

    assert (await client.get("/api/programs", headers=other)).json() == []
    assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.put(url, json=program(), headers=other)).status_code == 404
    assert (await client.delete(url, headers=other)).status_code == 404
    stolen = program(day("А", item(mine)))
    assert (await client.post("/api/programs", json=stolen, headers=other)).status_code == 404

    # An exercise of a program cannot be deleted; without the program it can.
    assert (await client.delete(f"/api/exercises/{mine}", headers=me)).status_code == 409
    assert (await client.delete(url, headers=me)).status_code == 204
    assert (await client.delete(f"/api/exercises/{mine}", headers=me)).status_code == 204


@pytest.mark.parametrize(
    "change", [{"reps_low": 13}, {"sets": 0}, {"scheme": "circle"}, {"rest_seconds": -1}]
)
async def test_invalid_target(
    client: AsyncClient, me: dict[str, str], change: dict[str, Any]
) -> None:
    body = program(day("А", item(1, **change)))

    assert (await client.post("/api/programs", json=body, headers=me)).status_code == 422


async def test_card_follows_the_active_program(client: AsyncClient, me: dict[str, str]) -> None:
    curl = await exercise_id(client, me, "Barbell Curl")
    await create(client, me, program(day("А", item(curl, sets=4, reps_low=5, reps_high=7))))

    suggestion = (await client.get(f"/api/exercises/{curl}", headers=me)).json()["suggestion"]

    assert (suggestion["sets"], suggestion["reps_low"], suggestion["reps_high"]) == (4, 5, 7)
    defaults = (await client.get("/api/programs/defaults", headers=me)).json()
    assert defaults == {
        "sets": 3,
        "reps": {"low": 8, "high": 12},
        "heavy_reps": {"low": 6, "high": 10},
    }


async def test_exercises_follow_the_program_unless_set_by_hand(
    client: AsyncClient, me: dict[str, str]
) -> None:
    bench, curl = [
        await exercise_id(client, me, query) for query in ("жим штанги лёжа", "сгибания на бицепс")
    ]
    item = {"scheme": "straight", "sets": 3, "reps_low": 8, "reps_high": 12, "rest_seconds": None}
    body = {
        "name": "Фулбади",
        "schedule": "rotation",
        "defaults": {
            "scheme": "straight",
            "sets": 4,
            "reps_low": 5,
            "reps_high": 8,
            "progression": "every",
        },
        "days": [
            {
                "id": None,
                "name": "А",
                "weekdays": [],
                "exercises": [
                    item | {"exercise_id": bench, "custom": False},
                    item | {"exercise_id": curl, "custom": True},
                ],
            }
        ],
    }

    saved = (await client.post("/api/programs", json=body, headers=me)).json()

    shared, own = saved["days"][0]["exercises"]
    assert (shared["sets"], shared["reps_low"], shared["progression"]) == (4, 5, "every")
    assert (own["sets"], own["reps_low"], own["progression"]) == (3, 8, "reps")
    assert saved["defaults"] == body["defaults"]

    started = await client.post(
        "/api/workouts",
        json={"today": date.today().isoformat(), "day_id": saved["days"][0]["id"]},
        headers=me,
    )
    assert started.json()["exercises"][0]["plan"]["sets"] == 4


async def test_analysis_of_a_program_is_private_and_lists_what_is_missing(
    client: AsyncClient, me: dict[str, str], make_init_data: InitDataFactory
) -> None:
    bench = await exercise_id(client, me, "жим штанги лежа")
    created = await create(client, me, program(day("А", item(bench, sets=4))))
    url = f"/api/programs/{created['id']}/analysis"

    result = (await client.get(url, headers=me)).json()
    assert result["verdict"] == "needs_work"
    chest = next(m for m in result["muscles"] if m["muscle"] == "chest")
    assert chest["sets"] == 4
    assert {"kind": "missing", "muscle": "abs"}.items() <= next(
        f for f in result["findings"] if f["muscle"] == "abs"
    ).items()
    assert result["days"][0]["name"] == "А"

    other = {"X-Init-Data": make_init_data(OTHER_ID)}
    assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.get("/api/programs/999999/analysis", headers=me)).status_code == 404


async def test_improvement_offers_exercises_and_makes_a_copy_with_what_changed(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    bench = await exercise_id(client, me, "жим штанги лежа")
    original = await create(client, me, program(day("А", item(bench, sets=4))))
    url = f"/api/programs/{original['id']}/improvement"

    offered = (await client.get(url, headers=me)).json()
    abs_gap = next(g for g in offered["gaps"] if g["muscle"] == "abs")
    assert abs_gap["kind"] == "missing"
    assert 1 <= len(abs_gap["options"]) <= 3
    assert abs_gap["day_id"] == original["days"][0]["id"]

    pick = abs_gap["options"][0]
    body = {
        "choices": [
            {
                "muscle": "abs",
                "exercise_id": pick["exercise_id"],
                "day_id": abs_gap["day_id"],
                "sets": abs_gap["sets_per_visit"],
            }
        ]
    }
    made = await client.post(url, json=body, headers=me)
    assert made.status_code == 201, made.text
    copy = made.json()
    assert copy["id"] != original["id"]
    assert copy["is_active"] is True
    assert [e["exercise_id"] for e in copy["days"][0]["exercises"]] == [bench, pick["exercise_id"]]
    assert any(
        a["reason"] == "added" and a["muscle"] == "abs" and a["added"] == pick["name"]
        for a in copy["adjustments"]
    )
    # The program it came from stays as it was, no longer the active one.
    kept = (await client.get(f"/api/programs/{original['id']}", headers=me)).json()
    assert len(kept["days"][0]["exercises"]) == 1
    assert kept["is_active"] is False


async def test_a_day_that_grows_too_long_asks_what_to_do(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    bench = await exercise_id(client, me, "жим штанги лежа")
    curl = await exercise_id(client, me, "Barbell Curl")
    created = await create(client, me, program(day("А", item(bench), item(curl, sets=3))))
    await client.put("/api/profile", json={"minutes": 20, "onboarded": True}, headers=me)
    url = f"/api/programs/{created['id']}/improvement"
    gap = next(
        g for g in (await client.get(url, headers=me)).json()["gaps"] if g["muscle"] == "abs"
    )
    choice = {
        "muscle": "abs",
        "exercise_id": gap["options"][0]["exercise_id"],
        "day_id": gap["day_id"],
        "sets": 4,
    }

    shown = (await client.post(f"{url}/preview", json={"choices": [choice]}, headers=me)).json()
    assert shown["days"][0]["over"] is True
    assert (await client.post(url, json={"choices": [choice]}, headers=me)).status_code == 409

    # The two exercises of the day are its main ones: there is nothing minor to take out.
    nothing = await client.post(url, json={"choices": [choice], "time": "trim"}, headers=me)
    assert nothing.status_code == 409

    kept = await client.post(url, json={"choices": [choice], "time": "extend"}, headers=me)
    assert kept.status_code == 201
    minutes = (await client.get("/api/profile", headers=me)).json()["minutes"]
    assert minutes > 20 and minutes % 5 == 0


async def test_minor_exercises_are_taken_out_when_the_person_asks_for_it(
    client: AsyncClient, me: dict[str, str]
) -> None:
    bench = await exercise_id(client, me, "жим штанги лежа")
    row = await exercise_id(client, me, "Barbell Row")
    curl = await exercise_id(client, me, "Barbell Curl")
    created = await create(
        client, me, program(day("А", item(bench), item(row), item(curl, sets=3)))
    )
    await client.put("/api/profile", json={"minutes": 30, "onboarded": True}, headers=me)
    url = f"/api/programs/{created['id']}/improvement"
    gaps = (await client.get(url, headers=me)).json()["gaps"]
    gap = next(g for g in gaps if g["muscle"] == "abs")
    choice = {
        "muscle": "abs",
        "exercise_id": gap["options"][0]["exercise_id"],
        "day_id": gap["day_id"],
        "sets": 4,
    }
    shown = (
        await client.post(f"{url}/preview", json={"choices": [choice], "time": "trim"}, headers=me)
    ).json()["days"][0]
    assert shown["removed"] == ["Подъём штанги на бицепс"]

    made = await client.post(url, json={"choices": [choice], "time": "trim"}, headers=me)
    assert made.status_code == 201, made.text
    ids = [e["exercise_id"] for e in made.json()["days"][0]["exercises"]]
    assert curl not in ids and choice["exercise_id"] in ids
    assert any(a["reason"] == "time" for a in made.json()["adjustments"])
