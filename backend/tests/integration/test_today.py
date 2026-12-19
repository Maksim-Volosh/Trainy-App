from datetime import date, timedelta

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import exercise_ids, headers, new_set

TODAY = date.today()


def plan(exercise_id: int) -> dict[str, object]:
    return {
        "exercise_id": exercise_id,
        "scheme": "straight",
        "sets": 3,
        "reps_low": 8,
        "reps_high": 12,
        "rest_seconds": None,
    }


async def make_program(client: AsyncClient, auth: dict[str, str]) -> tuple[list[int], int]:
    exercise = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    program = await client.post(
        "/api/programs",
        json={
            "name": "Два дня",
            "schedule": "rotation",
            "days": [
                {"id": None, "name": name, "weekdays": [], "exercises": [plan(exercise)]}
                for name in ("А", "Б")
            ],
        },
        headers=auth,
    )
    return [d["id"] for d in program.json()["days"]], exercise


async def do_workout(client: AsyncClient, auth: dict[str, str], day_id: int, day: date) -> None:
    workout = (
        await client.post(
            "/api/workouts", json={"today": day.isoformat(), "day_id": day_id}, headers=auth
        )
    ).json()
    item = workout["exercises"][0]
    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"
    for _ in range(3):
        await client.post(url, json=new_set(40, 12), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)


async def test_today_without_a_program(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    found = await client.get(
        "/api/today", params={"today": TODAY.isoformat()}, headers=headers(make_init_data)
    )
    body = found.json()
    assert body["day"] is None
    assert body["active"] is None
    assert len(body["muscles"]) == 14


async def test_the_next_day_follows_the_last_one(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    # A Wednesday and the Friday after it: the same week, whatever day the tests run.
    friday = date(2026, 12, 4)
    await do_workout(client, auth, days[0], friday - timedelta(days=2))

    body = (
        await client.get("/api/today", params={"today": friday.isoformat()}, headers=auth)
    ).json()
    assert body["day"]["id"] == days[1]
    assert body["day"]["number"] == 2
    row = body["day"]["exercises"][0]
    assert row["suggestion"]["weight"] == 42.5
    assert row["record_close"]
    assert not body["day"]["ask_break_reason"]
    chest = next(m for m in body["muscles"] if m["muscle"] == "chest")
    assert chest["sets"] == 3
    assert chest["sources"][0]["sets"] == 3
    # Two days of 3 sets in turn, no answer on how often: one turn a week.
    assert chest["planned"] == 6

    other = await client.get(
        "/api/today", params={"today": friday.isoformat(), "day_id": days[0]}, headers=auth
    )
    assert other.json()["day"]["id"] == days[0]
    # The day in turn is told while another one is chosen by hand, and not otherwise.
    assert other.json()["due_day_name"] == "Б"
    assert body["due_day_name"] is None

    monday = await client.get(
        "/api/today", params={"today": (friday + timedelta(days=3)).isoformat()}, headers=auth
    )
    chest = next(m for m in monday.json()["muscles"] if m["muscle"] == "chest")
    assert chest["sets"] == 0  # a new week


async def test_a_workout_finished_today_is_shown_as_done(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    friday = date(2026, 12, 4)
    before = await client.get("/api/today", params={"today": friday.isoformat()}, headers=auth)
    assert before.json()["done_today"] is None

    await do_workout(client, auth, days[0], friday)
    done = await database.fetchval("SELECT max(id) FROM workouts")

    same_day = await client.get("/api/today", params={"today": friday.isoformat()}, headers=auth)
    assert same_day.json()["done_today"] == done
    next_day = await client.get(
        "/api/today", params={"today": (friday + timedelta(days=1)).isoformat()}, headers=auth
    )
    assert next_day.json()["done_today"] is None


async def test_a_long_break_asks_for_its_reason(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await do_workout(client, auth, days[0], TODAY - timedelta(days=100))
    params = {"today": TODAY.isoformat()}
    # Someone who has just come to the app is not asked about the time before it.
    new = (await client.get("/api/today", params=params, headers=auth)).json()
    assert not new["day"]["ask_break_reason"]
    await database.execute("UPDATE users SET created_at = now() - interval '30 days'")
    rest = (await client.get("/api/today", params=params, headers=auth)).json()
    assert rest["day"]["ask_break_reason"]
    assert rest["day"]["exercises"][0]["suggestion"]["weight"] == 35
    sick = await client.get("/api/today", params={**params, "break_reason": "sick"}, headers=auth)
    assert sick.json()["day"]["exercises"][0]["suggestion"]["weight"] == 32.5


async def test_a_stale_exercise_is_not_taken_for_being_away(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, _ = await make_program(client, auth)
    await do_workout(client, auth, days[0], TODAY - timedelta(days=30))
    # Yesterday's workout was about something else.
    started = await client.post(
        "/api/workouts",
        json={"today": (TODAY - timedelta(days=1)).isoformat(), "day_id": None},
        headers=auth,
    )
    other = (await exercise_ids(client, auth, "сгибания на бицепс"))[0]
    url = f"/api/workouts/{started.json()['id']}"
    added = await client.post(f"{url}/exercises", json={"exercise_id": other}, headers=auth)
    item = added.json()["exercises"][0]
    await client.post(f"{url}/exercises/{item['id']}/sets", json=new_set(10, 10), headers=auth)
    await client.post(f"{url}/finish", headers=auth)

    body = (
        await client.get("/api/today", params={"today": TODAY.isoformat()}, headers=auth)
    ).json()

    assert not body["day"]["ask_break_reason"]


async def test_history_and_the_exercise_card(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    for ago in (28, 21, 14, 7):
        await do_workout(client, auth, days[0], TODAY - timedelta(days=ago))

    history = (await client.get("/api/history", headers=auth)).json()
    assert [w["performed_on"] for w in history] == sorted(
        (w["performed_on"] for w in history), reverse=True
    )
    assert history[0]["sets"] == 3
    assert history[0]["day_name"] == "А"

    card = (await client.get(f"/api/exercises/{exercise}", headers=auth)).json()
    assert card["working_weight"] == 40
    assert card["best_weight"]["weight"] == 40
    assert card["best_estimate"]["estimate"] == 56
    assert (card["status"], card["status_since"]) == ("low_data", None)

    for weeks in range(13, 4, -1):
        await do_workout(client, auth, days[0], TODAY - timedelta(weeks=weeks))
    card = (await client.get(f"/api/exercises/{exercise}", headers=auth)).json()
    assert card["status"] == "plateau"
    assert card["status_since"] == (TODAY - timedelta(weeks=13)).isoformat()
    assert len(card["status_history"]) == 13


async def test_a_missed_workout_is_asked_about_until_moved(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    program_id = (await client.get("/api/programs", headers=auth)).json()[0]["id"]
    yesterday = TODAY - timedelta(days=1)
    await client.put(
        f"/api/programs/{program_id}",
        json={
            "name": "Два дня",
            "schedule": "weekdays",
            "days": [
                {
                    "id": days[0],
                    "name": "А",
                    "weekdays": [yesterday.isoweekday()],
                    "exercises": [plan(exercise)],
                }
            ],
        },
        headers=auth,
    )
    # Programs made today have no past to miss.
    await database.execute("UPDATE programs SET created_at = now() - interval '30 days'")
    asked = {"today": TODAY.isoformat()}

    body = (await client.get("/api/today", params=asked, headers=auth)).json()
    assert body["missed"] == {
        "on": yesterday.isoformat(),
        "day_id": days[0],
        "day_name": "А",
        "original_date": yesterday.isoformat(),
    }

    change = {
        "day_id": days[0],
        "original_date": yesterday.isoformat(),
        "moved_to": TODAY.isoformat(),
        "reason": "sick",
    }
    assert (await client.put("/api/plan", json=change, headers=auth)).status_code == 204

    body = (await client.get("/api/today", params=asked, headers=auth)).json()
    assert body["missed"] is None
    assert body["day"]["id"] == days[0]
    planned = await client.get(
        "/api/plan", params={"start": TODAY.isoformat(), "end": TODAY.isoformat()}, headers=auth
    )
    assert [p["original_date"] for p in planned.json()] == [yesterday.isoformat()]


async def test_a_day_without_a_planned_workout_is_a_rest_day(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    exercise = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    tomorrow = TODAY + timedelta(days=1)
    await client.post(
        "/api/programs",
        json={
            "name": "По дням",
            "schedule": "weekdays",
            "days": [
                {
                    "id": None,
                    "name": "А",
                    "weekdays": [tomorrow.isoweekday()],
                    "exercises": [plan(exercise)],
                }
            ],
        },
        headers=auth,
    )
    params = {"today": TODAY.isoformat()}

    body = (await client.get("/api/today", params=params, headers=auth)).json()
    assert body["rest_day"]
    planned = body["days"][0]["planned"]
    assert planned["on"] == tomorrow.isoformat()

    # Counting today's workout for tomorrow makes today the planned day.
    await client.put(
        "/api/plan",
        json={
            "day_id": planned["day_id"],
            "original_date": planned["original_date"],
            "moved_to": TODAY.isoformat(),
        },
        headers=auth,
    )
    body = (await client.get("/api/today", params=params, headers=auth)).json()
    assert not body["rest_day"]


async def test_reading_writes_nothing_to_the_journal(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    await do_workout(client, auth, days[0], TODAY - timedelta(days=4))
    written = "SELECT count(*) FROM suggestions"
    before = await database.fetchval(written)

    for ago in (0, 1):
        params = {"today": (TODAY + timedelta(days=ago)).isoformat()}
        await client.get("/api/today", params=params, headers=auth)
    await client.get(f"/api/exercises/{exercise}", headers=auth)

    assert await database.fetchval(written) == before

    started = await client.post(
        "/api/workouts",
        json={"today": TODAY.isoformat(), "day_id": days[1]},
        headers=auth,
    )
    assert await database.fetchval(written) == before + 1
    await client.get(f"/api/workouts/{started.json()['id']}", headers=auth)
    await client.get("/api/workouts/current", headers=auth)
    assert await database.fetchval(written) == before + 1


async def test_the_target_comes_from_the_day_done_last(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    exercise = (await exercise_ids(client, auth, "сгибания на бицепс"))[0]
    heavy = {**plan(exercise), "reps_low": 5, "reps_high": 8, "custom": True}
    program = await client.post(
        "/api/programs",
        json={
            "name": "Два дня",
            "schedule": "rotation",
            "days": [
                {"id": None, "name": "А", "weekdays": [], "exercises": [plan(exercise)]},
                {"id": None, "name": "Б", "weekdays": [], "exercises": [heavy]},
            ],
        },
        headers=auth,
    )
    days = [d["id"] for d in program.json()["days"]]
    card_url = f"/api/exercises/{exercise}"

    card = (await client.get(card_url, headers=auth)).json()
    assert card["suggestion"]["reps_high"] == 12

    await do_workout(client, auth, days[1], TODAY - timedelta(days=3))
    card = (await client.get(card_url, headers=auth)).json()
    assert (card["suggestion"]["reps_low"], card["suggestion"]["reps_high"]) == (5, 8)

    started = await client.post(
        "/api/workouts", json={"today": TODAY.isoformat(), "day_id": None}, headers=auth
    )
    url = f"/api/workouts/{started.json()['id']}/exercises"
    added = (await client.post(url, json={"exercise_id": exercise}, headers=auth)).json()
    assert added["exercises"][0]["plan"]["reps_high"] == 8


async def test_the_explanation_draws_a_trend_from_the_fourth_workout(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    url = f"/api/exercises/{exercise}/why"
    params = {"today": TODAY.isoformat()}
    for weeks in (4, 3, 2):
        await do_workout(client, auth, days[0], TODAY - timedelta(weeks=weeks))
    assert (await client.get(url, params=params, headers=auth)).json()["trend"] == []

    await do_workout(client, auth, days[0], TODAY - timedelta(weeks=1))
    trend = (await client.get(url, params=params, headers=auth)).json()["trend"]
    assert [point["date"] for point in trend] == [
        (TODAY - timedelta(weeks=weeks)).isoformat() for weeks in (4, 3, 2, 1)
    ]
