"""A light week from the switch to the weight that comes back after it."""

from datetime import date, timedelta

from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_today import make_program
from tests.integration.test_workouts import Json, headers, new_set

MONDAY = date(2026, 12, 21)
WEDNESDAY = MONDAY + timedelta(days=2)


async def choose(client: AsyncClient, auth: dict[str, str], choice: str, day: date) -> None:
    saved = await client.put(
        "/api/light-week", json={"choice": choice, "today": day.isoformat()}, headers=auth
    )
    assert saved.status_code == 204


async def see(client: AsyncClient, auth: dict[str, str], day: date, **more: int) -> Json:
    params = {"today": day.isoformat(), **{k: str(v) for k, v in more.items()}}
    body: Json = (await client.get("/api/today", params=params, headers=auth)).json()
    return body


async def train(
    client: AsyncClient,
    auth: dict[str, str],
    day_id: int,
    day: date,
    weight: float,
    reps: list[int],
) -> Json:
    """The workout as it was after its last set, before it is finished."""
    asked = {"today": day.isoformat(), "day_id": day_id}
    workout: Json = (await client.post("/api/workouts", json=asked, headers=auth)).json()
    url = f"/api/workouts/{workout['id']}/exercises/{workout['exercises'][0]['id']}/sets"
    for count in reps:
        await client.post(url, json=new_set(weight, count), headers=auth)
    found = await client.get(f"/api/workouts/{workout['id']}", headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    last: Json = found.json()
    return last


async def test_the_whole_way(client: AsyncClient, make_init_data: InitDataFactory) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    await train(client, auth, days[0], MONDAY, 60, [12, 12, 12])

    await choose(client, auth, "this_week", WEDNESDAY)
    seen = await see(client, auth, WEDNESDAY)
    assert seen["light_week"] == {
        "on": True,
        "until": "2026-12-27",
        "planned_from": None,
        "offer": False,
    }
    advice = seen["day"]["exercises"][0]["suggestion"]
    assert (advice["weight"], advice["sets"], advice["main"]) == (55, 2, "light_week")
    card = (
        await client.get(
            f"/api/exercises/{exercise}", params={"today": WEDNESDAY.isoformat()}, headers=auth
        )
    ).json()
    assert card["suggestion"]["weight"] == 55

    light = await train(client, auth, days[1], WEDNESDAY, 55, [12, 12])
    item = light["exercises"][0]
    assert light["light_week"] is True
    assert item["suggestion"]["sets"] == 2
    # Every set at the top, yet nothing pushes further.
    assert item["next_time"] is None and item["adjustment"] is None
    assert light["easier_than_usual"] is False

    # Monday: the usual sets, and the step earned before the light week.
    after = await see(client, auth, MONDAY + timedelta(weeks=1))
    assert after["light_week"]["on"] is False
    advice = after["day"]["exercises"][0]["suggestion"]
    assert (advice["weight"], advice["sets"]) == (62.5, 3)

    history = (await client.get("/api/history", headers=auth)).json()
    assert [h["light_week"] for h in history] == [True, False]


async def test_one_warm_up_and_an_added_exercise_is_light_too(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await train(client, auth, days[0], MONDAY, 60, [10, 10, 10])
    await choose(client, auth, "this_week", WEDNESDAY)
    asked = {"today": WEDNESDAY.isoformat(), "day_id": days[1]}
    workout = (await client.post("/api/workouts", json=asked, headers=auth)).json()
    planned = workout["exercises"][0]["planned"]
    assert [p["type"] for p in planned] == ["warmup", "work", "work"]
    assert {p["weight"] for p in planned[1:]} == {55}

    other = (await client.get("/api/exercises", params={"q": "присед"}, headers=auth)).json()[0]
    changed = await client.post(
        f"/api/workouts/{workout['id']}/exercises", json={"exercise_id": other["id"]}, headers=auth
    )
    assert changed.json()["exercises"][1]["plan"]["sets"] == 2


async def test_the_day_can_still_be_shortened(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await train(client, auth, days[0], MONDAY, 60, [10, 10, 10])
    await choose(client, auth, "this_week", WEDNESDAY)
    seen = await see(client, auth, WEDNESDAY, minutes=10)
    assert seen["day"]["plan"] is not None
    asked = {"today": WEDNESDAY.isoformat(), "day_id": days[1], "minutes": 10}
    workout = (await client.post("/api/workouts", json=asked, headers=auth)).json()
    assert workout["light_week"] is True
    assert workout["exercises"][0]["plan"]["sets"] <= 2


async def test_next_week_ending_early_and_other_settings(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    await choose(client, auth, "next_week", WEDNESDAY)
    seen = (await see(client, auth, WEDNESDAY))["light_week"]
    assert (seen["on"], seen["planned_from"]) == (False, "2026-12-28")
    # The settings form knows nothing of the week and must not drop it.
    settings = (await client.get("/api/coach-settings", headers=auth)).json()
    await client.put("/api/coach-settings", json=settings, headers=auth)
    assert (await see(client, auth, date(2026, 12, 28)))["light_week"]["on"] is True
    await choose(client, auth, "off", date(2026, 12, 28))
    assert (await see(client, auth, date(2026, 12, 28)))["light_week"]["on"] is False


async def test_progress_does_not_see_a_light_week(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    start = MONDAY - timedelta(weeks=8)
    for week in range(8):
        await train(client, auth, days[0], start + timedelta(weeks=week), 60, [10, 10, 10])

    async def explained() -> Json:
        found = await client.get(
            f"/api/exercises/{exercise}/why",
            params={"today": (MONDAY + timedelta(days=3)).isoformat()},
            headers=auth,
        )
        body: Json = found.json()
        return body

    before = await explained()
    await choose(client, auth, "this_week", MONDAY)
    await train(client, auth, days[0], MONDAY, 40, [8, 8])
    await train(client, auth, days[1], WEDNESDAY, 40, [8, 8])
    after = await explained()
    assert after["status"] == before["status"]
    graph = (await client.get(f"/api/exercises/{exercise}/graph", headers=auth)).json()
    assert [p["light_week"] for p in graph["points"]] == [False] * 8 + [True, True]
