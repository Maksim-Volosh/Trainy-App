import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import OTHER_ID, InitDataFactory
from tests.integration.test_workouts import TODAY, headers, new_set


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
    assert preview["name"] == "Full Body, 3 дня"
    assert [d["name"] for d in preview["days"]] == ["День А", "День Б", "День В"]
    assert all(30 <= d["minutes"] <= 70 for d in preview["days"])
    names = [e["name"] for d in preview["days"] for e in d["exercises"]]
    assert not [n for n in names if "сидя" in n and "Жим гантелей" in n]

    created = await client.post("/api/programs/from-template", headers=auth)
    assert created.status_code == 201, created.text
    program = created.json()
    assert program["is_active"]
    assert program["schedule"] == "weekdays"
    first = program["days"][0]["exercises"][0]
    assert (first["progression"], first["sets"], first["reps_low"]) == ("every", 3, 8)
    assert [e["name"] for e in program["days"][0]["exercises"]] == [
        e["name"] for e in preview["days"][0]["exercises"]
    ]


async def test_a_beginner_finds_the_working_weight(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "beginner", "goal": "muscle", "days_per_week": 3, "minutes": 60}
    await client.put("/api/profile", json=answers, headers=auth)
    program = (await client.post("/api/programs/from-template", headers=auth)).json()
    day = program["days"][0]["id"]
    started = await client.post("/api/workouts", json={"today": TODAY, "day_id": day}, headers=auth)
    workout = started.json()
    press = workout["exercises"][0]
    assert press["suggestion"]["main"] == "first_time_light"
    assert press["suggestion"]["weight"] == 20
    assert press["probing"]
    assert press["how_to"] and press["how_to_open"]
    assert [(p["weight"], p["type"]) for p in press["planned"]] == [(20, "work")] * 3

    url = f"/api/workouts/{workout['id']}/exercises/{press['id']}/sets"
    heavier = []
    for weight, reps, left in ((20, 12, 4), (30, 12, 4), (40, 10, 2)):
        body = new_set(weight, reps, rest=False) | {"reps_in_reserve": left}
        sent = await client.post(url, json=body, headers=auth)
        press = sent.json()["exercises"][0]
        heavier.append((press["adjustment"]["code"], press["adjustment"]["weight"]))
    assert heavier == [("probe_up", 30), ("probe_up", 40), ("probe_found", 40)]
    assert [s["type"] for s in press["sets"]] == ["warmup", "warmup", "work"]
    assert [(p["weight"], p["reps"]) for p in press["planned"]] == [(40, 8)] * 3
    assert not press["probing"]


async def test_the_catalogue_is_sorted_by_fit_and_a_program_is_taken(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "over_three", "goal": "muscle", "days_per_week": 6, "minutes": 90}
    await client.put("/api/profile", json=answers, headers=auth)

    catalog = (await client.get("/api/templates/catalog", headers=auth)).json()
    assert 8 <= len(catalog) <= 14
    assert catalog[0]["id"] == "ppl"
    assert [c["fit"] for c in catalog] == sorted((c["fit"] for c in catalog), reverse=True)
    assert all(d["exercises"] and d["minutes"] > 0 for c in catalog for d in c["days"])

    by_history = (
        await client.get("/api/templates/catalog", params={"days_per_week": 3}, headers=auth)
    ).json()
    assert by_history[0]["days_per_week"] == 3

    created = await client.post("/api/programs/from-catalog/linear", headers=auth)
    assert created.status_code == 201, created.text
    program = created.json()
    assert program["is_active"]
    assert program["name"] == "Линейная прогрессия 3×5"
    assert [d["name"] for d in program["days"]] == ["День А", "День Б"]
    squat = program["days"][0]["exercises"][0]
    assert (squat["progression"], squat["sets"], squat["reps_low"]) == ("every", 3, 5)

    missing = await client.post("/api/programs/from-catalog/nothing", headers=auth)
    assert missing.status_code == 404


async def test_the_taken_program_is_current_until_the_user_changes_it(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await client.put(
        "/api/profile", json={"experience": "beginner", "days_per_week": 3}, headers=auth
    )

    async def current() -> list[str]:
        catalog = (await client.get("/api/templates/catalog", headers=auth)).json()
        return [c["id"] for c in catalog if c["is_current"]]

    assert await current() == []
    created = (await client.post("/api/programs/from-catalog/full3", headers=auth)).json()
    assert await current() == ["full3"]

    first = created["days"][0]["exercises"][0]
    first["sets"] += 1
    first["custom"] = True
    changed = await client.put(f"/api/programs/{created['id']}", json=created, headers=auth)
    assert changed.status_code == 200, changed.text
    assert await current() == []


async def test_an_excluded_knee_leaves_the_squats_out_of_the_programs(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "one_to_three", "goal": "muscle", "days_per_week": 3, "minutes": 60}
    await client.put("/api/profile", json=answers, headers=auth)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    coach["excluded"] = ["knee"]
    assert (await client.put("/api/coach-settings", json=coach, headers=auth)).status_code == 204

    preview = (await client.get("/api/templates/preview", headers=auth)).json()
    catalog = (await client.get("/api/templates/catalog", headers=auth)).json()
    programs = [preview, *catalog]
    for program in programs:
        for day in program["days"]:
            assert day["exercises"]
            names = [e["name"] for e in day["exercises"]]
            assert not [n for n in names if "присед" in n.lower() or "разгибания ног" in n.lower()]


async def test_a_made_program_tells_what_was_left_out_and_why(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "one_to_three", "goal": "muscle", "days_per_week": 3, "minutes": 60}
    await client.put("/api/profile", json=answers, headers=auth)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    coach["cautions"] = ["knee", "shoulder"]
    coach["excluded"] = ["knee"]
    await client.put("/api/coach-settings", json=coach, headers=auth)

    preview = (await client.get("/api/templates/preview", headers=auth)).json()
    knee = [a for a in preview["adjustments"] if a["area"] == "knee"]
    assert knee
    assert all(a["excluded"] for a in knee)
    assert any(a["removed"] == "Приседания со штангой" for a in knee), knee
    assert all(a["added"] != a["removed"] for a in knee)
    assert any(a["area"] == "shoulder" and not a["excluded"] for a in preview["adjustments"])

    created = (await client.post("/api/programs/from-template", headers=auth)).json()
    stored = (await client.get(f"/api/programs/{created['id']}", headers=auth)).json()
    assert stored["adjustments"] == preview["adjustments"]

    own = await client.post(
        "/api/programs",
        json={
            "name": "Своя",
            "schedule": "rotation",
            "defaults": {"scheme": "straight", "sets": 3, "reps_low": 8, "reps_high": 12},
            "days": [{"id": None, "name": "А", "weekdays": [], "exercises": []}],
        },
        headers=auth,
    )
    assert own.status_code == 201, own.text
    assert own.json()["adjustments"] == []


async def test_the_planned_sets_change_on_every_day_of_the_active_program(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "beginner", "goal": "muscle", "days_per_week": 3, "minutes": 60}
    await client.put("/api/profile", json=answers, headers=auth)
    program = (await client.post("/api/programs/from-template", headers=auth)).json()
    exercise = program["days"][0]["exercises"][0]["exercise_id"]

    changed = await client.put(
        f"/api/exercises/{exercise}/planned-sets", json={"sets": 2}, headers=auth
    )
    assert changed.status_code == 204, changed.text
    saved = (await client.get(f"/api/programs/{program['id']}", headers=auth)).json()
    planned = [
        e["sets"] for d in saved["days"] for e in d["exercises"] if e["exercise_id"] == exercise
    ]
    assert planned and all(sets == 2 for sets in planned)

    other = headers(make_init_data, OTHER_ID)
    foreign = await client.put(
        f"/api/exercises/{exercise}/planned-sets", json={"sets": 2}, headers=other
    )
    assert foreign.status_code == 404


async def test_another_style_puts_fixed_reps_growing_every_time_in_the_plan(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    answers = {"experience": "beginner", "goal": "muscle", "days_per_week": 3, "minutes": 60}
    await client.put("/api/profile", json=answers, headers=auth)
    program = (await client.post("/api/programs/from-template", headers=auth)).json()
    exercise = program["days"][0]["exercises"][0]["exercise_id"]

    changed = await client.put(
        f"/api/exercises/{exercise}/planned-sets", json={"sets": 5, "reps": 5}, headers=auth
    )
    assert changed.status_code == 204, changed.text
    saved = (await client.get(f"/api/programs/{program['id']}", headers=auth)).json()
    planned = [e for d in saved["days"] for e in d["exercises"] if e["exercise_id"] == exercise]
    assert {(e["sets"], e["reps_low"], e["reps_high"], e["progression"]) for e in planned} == {
        (5, 5, 5, "every")
    }


async def test_keeping_the_range_survives_the_settings_form(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    found = await client.get("/api/exercises", params={"q": "жим штанги лёжа"}, headers=auth)
    exercise = found.json()[0]["id"]

    kept = await client.put(f"/api/exercises/{exercise}/range-kept", headers=auth)
    assert kept.status_code == 204, kept.text
    form = {"step": None, "rest_seconds": 120, "weight_type": None, "note": None}
    saved = await client.put(f"/api/exercises/{exercise}/settings", json=form, headers=auth)
    assert saved.status_code == 204, saved.text

    query = "SELECT range_kept, rest_seconds FROM exercise_settings WHERE exercise_id = $1"
    row = await database.fetchrow(query, exercise)
    assert row is not None and (row["range_kept"], row["rest_seconds"]) == (True, 120)
