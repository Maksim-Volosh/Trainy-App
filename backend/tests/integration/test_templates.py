from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import headers


async def test_the_answers_lead_to_a_program_taken_in_one_tap(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "beginner", "goal": "muscle", "days_per_week": 3, "minutes": 60}
    saved = await client.put("/api/profile", json=answers, headers=auth)
    assert saved.status_code < 300, saved.text
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    coach["cautions"] = ["shoulder"]
    put = await client.put("/api/coach-settings", json=coach, headers=auth)
    assert put.status_code == 204, put.text

    preview = (await client.get("/api/templates/preview", headers=auth)).json()
    assert preview["name"] == "Всё тело, 3 дня"
    assert [d["name"] for d in preview["days"]] == ["День А", "День Б", "День В"]
    assert all(30 <= d["minutes"] <= 70 for d in preview["days"])
    names = [e["name"] for d in preview["days"] for e in d["exercises"]]
    assert not [n for n in names if "сидя" in n and "Жим гантелей" in n]

    created = await client.post("/api/programs/from-template", headers=auth)
    assert created.status_code == 201, created.text
    program = created.json()
    assert program["is_active"]
    assert program["schedule"] == "rotation"
    first = program["days"][0]["exercises"][0]
    assert (first["progression"], first["sets"], first["reps_low"]) == ("every", 3, 8)
    assert [e["name"] for e in program["days"][0]["exercises"]] == [
        e["name"] for e in preview["days"][0]["exercises"]
    ]
