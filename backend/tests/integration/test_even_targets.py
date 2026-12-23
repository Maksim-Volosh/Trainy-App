"""The trial switch of even targets and what the API says with it on."""

from datetime import date, timedelta

from httpx import AsyncClient

from tests.integration.conftest import OTHER_ID, InitDataFactory
from tests.integration.test_today import make_program
from tests.integration.test_workouts import Json, headers, new_set

DAY = date(2026, 12, 2)


async def turn_on(client: AsyncClient, auth: dict[str, str]) -> None:
    saved = await client.put("/api/admin/even-targets", json={"on": True}, headers=auth)
    assert saved.status_code == 204


async def start(
    client: AsyncClient, auth: dict[str, str], day_id: int, day: date
) -> tuple[Json, str]:
    workout = (
        await client.post(
            "/api/workouts", json={"today": day.isoformat(), "day_id": day_id}, headers=auth
        )
    ).json()
    item = workout["exercises"][0]
    return workout, f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"


async def did(
    client: AsyncClient, auth: dict[str, str], day_id: int, day: date, reps: list[int]
) -> None:
    workout, url = await start(client, auth, day_id, day)
    for count in reps:
        await client.post(url, json=new_set(40, count), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)


async def test_only_an_admin_turns_even_targets_on(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    admin, user = headers(make_init_data), headers(make_init_data, OTHER_ID)
    refused = await client.put("/api/admin/even-targets", json={"on": True}, headers=user)
    assert refused.status_code == 403

    coach = (await client.get("/api/coach-settings", headers=admin)).json()
    assert coach["even_targets"] is False
    await turn_on(client, admin)
    # The settings form neither turns it on nor off.
    await client.put("/api/coach-settings", json={**coach, "keep_awake": False}, headers=admin)
    await client.put("/api/coach-settings", json={**coach, "even_targets": True}, headers=user)

    assert (await client.get("/api/coach-settings", headers=admin)).json()["even_targets"]
    assert not (await client.get("/api/coach-settings", headers=user)).json()["even_targets"]


async def test_without_the_switch_there_are_no_targets(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await did(client, auth, days[0], DAY, [12, 10, 8])

    workout, _ = await start(client, auth, days[1], DAY + timedelta(days=3))

    assert workout["exercises"][0]["suggestion"]["targets"] is None
    assert all(row["open_to"] is None for row in workout["exercises"][0]["planned"])


async def test_the_three_places_ask_for_the_same_repetitions(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    await turn_on(client, auth)
    await did(client, auth, days[0], DAY, [12, 10, 8])
    today = DAY + timedelta(days=3)
    params = {"today": today.isoformat()}

    home = (await client.get("/api/today", params=params, headers=auth)).json()
    card = (await client.get(f"/api/exercises/{exercise}", params=params, headers=auth)).json()
    workout, _ = await start(client, auth, days[1], today)

    view = workout["exercises"][0]
    targets = view["suggestion"]["targets"]
    assert targets["reps"] == [11, 10, 10]
    assert card["suggestion"]["targets"] == targets
    assert home["day"]["exercises"][0]["suggestion"]["targets"] == targets
    rows = [(r["reps"], r["open_to"]) for r in view["planned"] if r["type"] == "work"]
    assert rows == [(11, 12), (10, 12), (10, 12)]


async def test_the_exercise_ends_with_a_verdict(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await turn_on(client, auth)
    await did(client, auth, days[0], DAY, [12, 10, 9])

    _, url = await start(client, auth, days[1], DAY + timedelta(days=3))
    after: list[Json] = []
    for count in (11, 11, 11):
        sent = await client.post(url, json=new_set(40, count, reps_in_reserve=4), headers=auth)
        after.append(sent.json()["exercises"][0])

    # A light set on a known exercise brings no heavier weight before all are done.
    assert after[0]["adjustment"]["code"] == "easy_later"
    assert after[0]["verdict"] is None and after[1]["verdict"] is None
    assert after[2]["verdict"]["code"] == "raise_easy"
    assert after[2]["next_time"] is None


async def test_fewer_sets_every_time_get_their_verdict_after_the_workout(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await turn_on(client, auth)
    await did(client, auth, days[0], DAY, [11, 10])

    workout, url = await start(client, auth, days[1], DAY + timedelta(days=3))
    await client.post(url, json=new_set(40, 11), headers=auth)
    sent = await client.post(url, json=new_set(40, 11), headers=auth)
    # The third set may still come.
    assert sent.json()["exercises"][0]["verdict"] is None

    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    done = (await client.get(f"/api/workouts/{workout['id']}", headers=auth)).json()
    verdict = done["exercises"][0]["verdict"]
    assert verdict["code"] == "goal_met"
    assert (verdict["params"]["total"], verdict["params"]["more"]) == ("22", "1")


async def test_more_repetitions_are_noticed_without_the_switch(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    for index, reps in enumerate(([10, 8, 8], [10, 9, 8], [10, 10, 9], [10, 10, 10])):
        await did(client, auth, days[index % 2], DAY + timedelta(days=3 * index), reps)
    today = (DAY + timedelta(days=12)).isoformat()

    progress = (await client.get("/api/progress", params={"today": today}, headers=auth)).json()
    row = next(r for r in progress["exercises"] if r["exercise_id"] == exercise)
    graph = (await client.get(f"/api/exercises/{exercise}/graph", headers=auth)).json()["points"]

    assert row["reps_trend"]["direction"] == "up"
    assert [point["win"] is not None for point in graph] == [False, True, True, True]


async def test_one_exercise_can_go_back_to_the_former_way(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    await turn_on(client, auth)
    await did(client, auth, days[0], DAY, [12, 10, 8])
    today = DAY + timedelta(days=3)
    url, params = f"/api/exercises/{exercise}", {"today": today.isoformat()}

    saved = await client.put(f"{url}/even-targets", json={"on": False}, headers=auth)
    assert saved.status_code == 204
    # The settings form does not wipe the answer, whether it knows of it or not.
    form = {"step": 5, "rest_seconds": None, "weight_type": None, "note": None}
    await client.put(f"{url}/settings", json=form, headers=auth)
    card = (await client.get(url, params=params, headers=auth)).json()
    assert card["settings"]["even_targets"] is False
    assert card["suggestion"]["targets"] is None

    await client.put(f"{url}/settings", json={**form, "even_targets": True}, headers=auth)
    card = (await client.get(url, params=params, headers=auth)).json()
    assert card["suggestion"]["targets"] is not None


async def test_a_stuck_user_is_offered_the_next_weight_and_gets_used_to_it(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await turn_on(client, auth)
    history = [[12, 11, 11], [12, 11, 10], [11, 11, 10], [12, 11, 10], [11, 11, 11]]
    for number, reps in enumerate(history):
        await did(client, auth, days[number % 2], DAY + timedelta(days=3 * number), reps)

    workout, url = await start(client, auth, days[1], DAY + timedelta(days=15))

    suggestion = workout["exercises"][0]["suggestion"]
    offered = [o for o in suggestion["options"] if o["choice"] == "stuck"]
    assert suggestion["weight"] == 40
    assert [o["weight"] for o in offered] == [42.5]

    sent = await client.post(url, json=new_set(42.5, 7), headers=auth)

    # A rep under the range on the weight just taken is part of getting used to it.
    assert sent.json()["exercises"][0]["adjustment"]["code"] == "new_weight_ok"
