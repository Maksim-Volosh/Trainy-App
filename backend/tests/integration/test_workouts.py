from typing import Any
from uuid import uuid4

import asyncpg
import pytest
from httpx import AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.domain.entities.survey import SurveyStep
from app.domain.interfaces.messenger import IMessenger
from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory

TODAY = "2026-12-10"
Json = dict[str, Any]


def headers(make_init_data: InitDataFactory, user: int = ALLOWED_ID) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(user)}


async def exercise_ids(client: AsyncClient, auth: dict[str, str], query: str) -> list[int]:
    found = await client.get("/api/exercises", params={"q": query}, headers=auth)
    return [e["id"] for e in found.json()]


def new_set(weight: float = 20, reps: int = 10, **extra: object) -> Json:
    return {
        "client_key": uuid4().hex,
        "type": "work",
        "weight": weight,
        "reps": reps,
        **extra,
    }


async def start_with_exercise(client: AsyncClient, auth: dict[str, str]) -> tuple[Json, str]:
    """A running empty workout with a bench press; the URL of its sets."""
    exercise = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    workout = (await client.post("/api/workouts", json={"today": TODAY}, headers=auth)).json()
    added = await client.post(
        f"/api/workouts/{workout['id']}/exercises",
        json={"exercise_id": exercise},
        headers=auth,
    )
    item = added.json()["exercises"][0]
    return added.json(), f"/api/workouts/{workout['id']}/exercises/{item['id']}/sets"


class FakeMessenger(IMessenger):
    def __init__(self) -> None:
        self.sent: list[int] = []
        self.deleted: list[int] = []
        self.files: list[tuple[int, str, bytes]] = []
        self.reminders: list[tuple[int, str, str]] = []
        self.surveys: list[tuple[int, SurveyStep]] = []

    async def close(self) -> None:
        pass

    async def send_file(self, telegram_id: int, name: str, content: bytes) -> None:
        self.files.append((telegram_id, name, content))

    async def send_reminder(
        self,
        telegram_id: int,
        text: str,
        app_url: str,
        language: str = "ru",
        *,
        html: bool = False,
    ) -> None:
        self.reminders.append((telegram_id, text, app_url))

    async def send_survey(self, telegram_id: int, step: SurveyStep, app_url: str) -> None:
        self.surveys.append((telegram_id, step))

    async def send_rest_over(self, telegram_id: int, language: str) -> int:
        self.sent.append(telegram_id)
        return len(self.sent)

    async def delete(self, telegram_id: int, message_id: int) -> None:
        self.deleted.append(message_id)


async def run_worker(settings: Settings, messenger: FakeMessenger) -> None:
    from datetime import UTC, datetime

    container = Container(settings, messenger)
    async with container.request_scope() as scope:
        await scope.deliver_rest_messages().execute(datetime.now(UTC))
    await container.close()


async def test_a_workout_from_start_to_finish(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    assert (await client.get("/api/workouts/current", headers=auth)).json() is None
    workout, sets_url = await start_with_exercise(client, auth)
    item = workout["exercises"][0]
    assert item["suggestion"]["weight"] is None
    assert [row["weight"] for row in item["planned"]] == [None, None, None]

    body = new_set(40, 9, type="failure")
    first = (await client.post(sets_url, json=body, headers=auth)).json()
    done = first["exercises"][0]["sets"]
    assert done[0]["reps_in_reserve"] == 0
    assert first["rest"]["seconds"] == 150
    assert [row["weight"] for row in first["exercises"][0]["planned"]] == [37.5, 37.5]
    assert first["exercises"][0]["adjustment"]["code"] == "too_heavy"

    again = (await client.post(sets_url, json=body, headers=auth)).json()
    assert len(again["exercises"][0]["sets"]) == 1

    restarted = (await client.post("/api/workouts", json={"today": TODAY}, headers=auth)).json()
    assert restarted["id"] == workout["id"]

    url = f"/api/workouts/{workout['id']}"
    finished = (await client.post(f"{url}/finish", headers=auth)).json()
    assert finished["finished_at"] is not None
    assert finished["rest"] is None
    assert (await client.get("/api/workouts/current", headers=auth)).json() is None
    assert await database.fetchval("SELECT count(*) FROM rest_messages") == 0


async def test_an_empty_workout_is_dropped_on_finish(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, _ = await start_with_exercise(client, auth)
    response = await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    assert response.json() is None
    assert await database.fetchval("SELECT count(*) FROM workouts") == 0


async def test_the_next_workout_gets_a_suggestion_and_records(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    for _ in range(3):
        await client.post(sets_url, json=new_set(40, 12), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)

    workout, sets_url = await start_with_exercise(client, auth)
    item = workout["exercises"][0]
    assert item["suggestion"]["weight"] == 42.5
    assert item["recent"][0]["sets"][0]["weight"] == 40
    done = (await client.post(sets_url, json=new_set(42.5, 8), headers=auth)).json()
    record = done["exercises"][0]["sets"][0]["record"]
    assert record["color"] == "gold"
    assert "weight" in record["kinds"]
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    assert (
        await database.fetchval(
            "SELECT outcome FROM suggestions WHERE workout_id = $1", workout["id"]
        )
        == "accepted"
    )


async def test_an_easy_lighter_set_keeps_the_advised_goal(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    for _ in range(3):
        await client.post(sets_url, json=new_set(40, 12), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)

    workout, sets_url = await start_with_exercise(client, auth)
    assert workout["exercises"][0]["suggestion"]["weight"] == 42.5
    # 37.5 for many repetitions is easy, but 40 is already the step above it.
    done = (
        await client.post(sets_url, json=new_set(37.5, 15, reps_in_reserve=3), headers=auth)
    ).json()
    item = done["exercises"][0]
    assert item["adjustment"]["code"] == "goal_kept"
    assert item["adjustment"]["params"]["reserve"] == "3"
    assert item["adjustment"]["weight"] == 42.5
    assert item["suggestion"]["weight"] == 42.5
    # The advice stands: the next sets are the advised weight, as the suggestion plans them.
    assert [(p["weight"], p["reps"]) for p in item["planned"] if p["type"] == "work"] == [
        (42.5, 8)
    ] * 2


async def test_only_the_first_exercise_on_a_muscle_warms_it_up(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    dumbbells = (await exercise_ids(client, auth, "жим гантелей лёжа"))[0]

    async def add_dumbbells(workout_id: int) -> Json:
        added = await client.post(
            f"/api/workouts/{workout_id}/exercises", json={"exercise_id": dumbbells}, headers=auth
        )
        body: Json = added.json()
        return body

    workout, sets_url = await start_with_exercise(client, auth)
    second = (await add_dumbbells(workout["id"]))["exercises"][1]
    second_url = f"/api/workouts/{workout['id']}/exercises/{second['id']}/sets"
    for _ in range(3):
        await client.post(sets_url, json=new_set(40, 10), headers=auth)
        await client.post(second_url, json=new_set(30, 10), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)

    workout, _ = await start_with_exercise(client, auth)
    first, after = (await add_dumbbells(workout["id"]))["exercises"]
    rows = [(row["type"], row["weight"], row["reps"]) for row in first["planned"]]
    assert rows[:2] == [("warmup", 20, 8), ("warmup", 30, 4)]
    # The chest is warm by the second exercise on it.
    assert after["suggestion"]["weight"] == 30
    assert {row["type"] for row in after["planned"]} == {"work"}


async def test_sets_can_be_corrected_and_the_last_one_removes_the_workout(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    added = (await client.post(sets_url, json=new_set(), headers=auth)).json()
    set_id = added["exercises"][0]["sets"][0]["id"]
    url = f"/api/workouts/{workout['id']}"
    await client.post(f"{url}/finish", headers=auth)

    changed = await client.put(
        f"{url}/sets/{set_id}",
        json={"type": "warmup", "weight": 15, "reps": 8},
        headers=auth,
    )
    assert changed.json()["exercises"][0]["sets"][0]["weight"] == 15
    removed = await client.delete(f"{url}/sets/{set_id}", headers=auth)
    assert removed.json() is None
    assert await database.fetchval("SELECT count(*) FROM workouts") == 0


async def test_rest_message_is_sent_moved_and_deleted(
    client: AsyncClient,
    database: asyncpg.Connection,
    make_init_data: InitDataFactory,
    settings: Settings,
) -> None:
    auth = headers(make_init_data)
    _, sets_url = await start_with_exercise(client, auth)
    await client.post(sets_url, json=new_set(), headers=auth)
    messenger = FakeMessenger()
    await run_worker(settings, messenger)
    assert messenger.sent == []

    await client.post("/api/rest/adjust", json={"delta": 15}, headers=auth)
    current = (await client.get("/api/workouts/current", headers=auth)).json()
    assert current["rest"]["seconds"] == 165
    assert current["exercises"][0]["rest_seconds"] == 165
    # The buttons are for this rest only: the exercise's saved settings stay untouched.
    assert await database.fetchval("SELECT count(*) FROM exercise_settings") == 0

    await database.execute("UPDATE rest_messages SET fire_at = now() - interval '1 second'")
    await run_worker(settings, messenger)
    assert messenger.sent == [ALLOWED_ID]
    await run_worker(settings, messenger)
    assert len(messenger.sent) == 1
    assert messenger.deleted == []

    await client.post("/api/rest/seen", headers=auth)
    await run_worker(settings, messenger)
    assert messenger.deleted == [1]
    assert await database.fetchval("SELECT count(*) FROM rest_messages") == 0


async def test_skipping_the_rest_cancels_the_message(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    _, sets_url = await start_with_exercise(client, auth)
    await client.post(sets_url, json=new_set(), headers=auth)
    assert await database.fetchval("SELECT count(*) FROM rest_messages") == 1
    await client.post("/api/rest/skip", headers=auth)
    assert await database.fetchval("SELECT count(*) FROM rest_messages") == 0
    current = (await client.get("/api/workouts/current", headers=auth)).json()
    assert current["rest"] is None


async def test_a_forgotten_workout_ends_at_its_last_set(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    _, sets_url = await start_with_exercise(client, auth)
    await client.post(sets_url, json=new_set(), headers=auth)
    await database.execute("UPDATE sets SET done_at = now() - interval '5 hours'")
    await database.execute("UPDATE workouts SET started_at = now() - interval '6 hours'")

    assert (await client.get("/api/workouts/current", headers=auth)).json() is None
    row = await database.fetchrow(
        "SELECT finished_at = (SELECT max(done_at) FROM sets) AS at_last FROM workouts"
    )
    assert row["at_last"]


async def test_replacing_keeps_what_was_done(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    item = workout["exercises"][0]
    base = f"/api/workouts/{workout['id']}/exercises/{item['id']}"
    similar = (await client.get(f"{base}/replacements", headers=auth)).json()
    assert 0 < len(similar) <= 5
    await client.post(sets_url, json=new_set(), headers=auth)

    replaced = await client.post(
        f"{base}/replace",
        json={"exercise_id": similar[0]["id"], "reason": "busy"},
        headers=auth,
    )
    exercises = replaced.json()["exercises"]
    assert [e["exercise_id"] for e in exercises] == [item["exercise_id"], similar[0]["id"]]
    assert exercises[1]["replaced_name"] == item["name"]

    order = [exercises[1]["id"], exercises[0]["id"]]
    moved = await client.put(
        f"/api/workouts/{workout['id']}/order", json={"ids": order}, headers=auth
    )
    assert [e["id"] for e in moved.json()["exercises"]] == order


async def test_a_workout_of_a_program_day_uses_its_targets(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    exercise = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    program = await client.post(
        "/api/programs",
        json={
            "name": "Программа",
            "schedule": "rotation",
            "days": [
                {
                    "id": None,
                    "name": "Грудь",
                    "weekdays": [],
                    "exercises": [
                        {
                            "exercise_id": exercise,
                            "scheme": "straight",
                            "sets": 4,
                            "reps_low": 5,
                            "reps_high": 8,
                            "rest_seconds": 200,
                        }
                    ],
                }
            ],
        },
        headers=auth,
    )
    day = program.json()["days"][0]["id"]
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": day}, headers=auth)
    ).json()
    assert workout["day_name"] == "Грудь"
    assert workout["exercises"][0]["plan"]["sets"] == 4
    assert workout["exercises"][0]["rest_seconds"] == 200

    foreign = await client.post(
        "/api/workouts",
        json={"today": TODAY, "day_id": day},
        headers=headers(make_init_data, OTHER_ID),
    )
    assert foreign.status_code == 404


async def test_a_workout_of_another_user_is_not_visible(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    workout, sets_url = await start_with_exercise(client, headers(make_init_data))
    stranger = headers(make_init_data, OTHER_ID)
    url = f"/api/workouts/{workout['id']}"
    assert (await client.get(url, headers=stranger)).status_code == 404
    assert (await client.delete(url, headers=stranger)).status_code == 404
    assert (await client.post(sets_url, json=new_set(), headers=stranger)).status_code == 404


async def test_parallel_starts_and_taps_do_not_duplicate(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    import asyncio

    auth = headers(make_init_data)
    await client.get("/api/me", headers=auth)
    await asyncio.gather(
        *(client.post("/api/workouts", json={"today": TODAY}, headers=auth) for _ in range(5))
    )
    assert await database.fetchval("SELECT count(*) FROM workouts") == 1
    _, sets_url = await start_with_exercise(client, auth)
    body = new_set()
    await asyncio.gather(*(client.post(sets_url, json=body, headers=auth) for _ in range(5)))
    assert await database.fetchval("SELECT count(*) FROM sets") == 1


async def test_a_replaced_exercise_has_no_rows_left_and_can_still_be_deleted(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    own = await client.post(
        "/api/exercises",
        json={
            "name": "Мой жим",
            "primary_muscles": ["chest"],
            "secondary_muscles": [],
            "equipment": "machine",
            "movement_type": "horizontal_press",
            "is_compound": True,
            "weight_type": "total",
        },
        headers=auth,
    )
    mine = own.json()["id"]
    other = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    workout = (await client.post("/api/workouts", json={"today": TODAY}, headers=auth)).json()
    url = f"/api/workouts/{workout['id']}"
    added = await client.post(f"{url}/exercises", json={"exercise_id": mine}, headers=auth)
    item = added.json()["exercises"][0]["id"]
    replaced = await client.post(
        f"{url}/exercises/{item}/replace",
        json={"exercise_id": other, "reason": "missing"},
        headers=auth,
    )
    assert replaced.json()["exercises"][0]["replaced_name"] == "Мой жим"
    assert (await client.delete(f"/api/exercises/{mine}", headers=auth)).status_code == 204

    _, sets_url = await start_with_exercise(client, auth)
    await client.post(sets_url, json=new_set(), headers=auth)
    first = (await client.get(url, headers=auth)).json()["exercises"][-1]
    base = f"{url}/exercises/{first['id']}"
    similar = (await client.get(f"{base}/replacements", headers=auth)).json()
    after = await client.post(
        f"{base}/replace",
        json={"exercise_id": similar[0]["id"], "reason": "busy"},
        headers=auth,
    )
    old = next(e for e in after.json()["exercises"] if e["id"] == first["id"])
    assert old["planned"] == []


async def test_recorded_sets_change_places(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    for reps in (12, 10, 8):
        done = (await client.post(sets_url, json=new_set(40, reps), headers=auth)).json()
    first, second, third = [s["id"] for s in done["exercises"][0]["sets"]]

    url = f"{sets_url}/order"
    # An unknown ID is ignored, a missing one stays at the end.
    moved = await client.put(url, json={"ids": [third, 999_999, first]}, headers=auth)

    assert moved.status_code == 200
    assert [s["id"] for s in moved.json()["exercises"][0]["sets"]] == [third, first, second]
    again = (await client.get(f"/api/workouts/{workout['id']}", headers=auth)).json()
    assert [s["reps"] for s in again["exercises"][0]["sets"]] == [8, 12, 10]


async def test_a_sharp_drop_asks_for_a_longer_rest(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    await client.post(sets_url, json=new_set(80, 12), headers=auth)
    # The first set was recorded two minutes ago: about 75 seconds of rest.
    await database.execute("UPDATE sets SET done_at = done_at - interval '2 minutes'")

    body = (await client.post(sets_url, json=new_set(80, 8), headers=auth)).json()

    item = body["exercises"][0]
    advice = item["adjustment"]
    assert (advice["code"], advice["params"]["first"], advice["params"]["reps"]) == (
        "rest_more",
        "12",
        "8",
    )
    url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/rest-more"
    longer = (await client.post(url, headers=auth)).json()
    assert longer["exercises"][0]["rest_seconds"] == item["rest_seconds"] + 60
    assert longer["rest"]["seconds"] == body["rest"]["seconds"] + 60


async def test_the_answers_of_the_user_change_the_next_suggestion(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    for reps in (18, 17, 16):
        await client.post(sets_url, json=new_set(60, reps), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    details = {"feeling": None, "felt_easier": "yes", "note": None, "break_reason": None}
    await client.put(f"/api/workouts/{workout['id']}", json=details, headers=auth)

    workout, _ = await start_with_exercise(client, auth)
    assert workout["exercises"][0]["suggestion"]["main"] == "bold_by_answer"

    url = f"/api/workouts/{workout['id']}"
    tired = {**details, "feeling": 2, "felt_easier": None}
    held = (await client.put(url, json=tired, headers=auth)).json()
    assert held["exercises"][0]["suggestion"]["main"] == "readiness_hold"
    assert held["exercises"][0]["suggestion"]["weight"] == 60

    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    await client.put("/api/coach-settings", json={**coach, "readiness": False}, headers=auth)
    free = (await client.get(url, headers=auth)).json()
    assert free["exercises"][0]["suggestion"]["weight"] > 60


async def test_a_workout_is_cut_to_the_time_and_gives_back_what_was_left_out(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    names = ["жим штанги лёжа", "присед со штангой", "подъём гантелей на бицепс"]
    ids = [(await exercise_ids(client, auth, name))[0] for name in names]
    plan = {"scheme": "straight", "sets": 3, "reps_low": 8, "reps_high": 12, "rest_seconds": None}
    program = await client.post(
        "/api/programs",
        json={
            "name": "Программа",
            "schedule": "rotation",
            "days": [
                {
                    "id": None,
                    "name": "Всё",
                    "weekdays": [],
                    "exercises": [{"exercise_id": i, **plan} for i in ids],
                }
            ],
        },
        headers=auth,
    )
    day_id = program.json()["days"][0]["id"]

    seen = await client.get(f"/api/today?today={TODAY}&minutes=10", headers=auth)
    cut = seen.json()["day"]["plan"]
    assert not cut["fits"] and cut["minutes_estimate"] < seen.json()["day"]["minutes"]
    assert [c["exercise_id"] for c in cut["changes"] if c["kind"] == "removed"] == [ids[2]]

    started = await client.post(
        "/api/workouts", json={"today": TODAY, "day_id": day_id, "minutes": 10}, headers=auth
    )
    workout = started.json()
    assert workout["shortened"]
    assert [e["exercise_id"] for e in workout["exercises"]] == ids[:2]
    assert [e["plan"]["sets"] for e in workout["exercises"]] == [2, 2]
    assert [e["rest_seconds"] for e in workout["exercises"]] == [120, 120]
    assert [r["exercise_id"] for r in workout["removed"]] == [ids[2]]
    assert [r["reason"] for r in workout["removed"]] == ["time_budget"]

    url = f"/api/workouts/{workout['id']}/exercises/restore"
    for _ in range(2):  # a second tap adds nothing
        restored = (await client.post(url, json={"exercise_id": ids[2]}, headers=auth)).json()
    assert [e["exercise_id"] for e in restored["exercises"]] == ids
    assert restored["exercises"][2]["plan"]["sets"] == 3
    assert restored["removed"] == [] and restored["shortened"]


async def test_more_rest_before_the_last_set_when_the_user_turns_it_on(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    coach = (await client.get("/api/coach-settings", headers=auth)).json()
    await client.put(
        "/api/coach-settings",
        json={**coach, "last_set_rest": True, "last_set_rest_seconds": 75},
        headers=auth,
    )
    workout, sets_url = await start_with_exercise(client, auth)
    rests = []
    for reps in (10, 10, 9):
        body = (await client.post(sets_url, json=new_set(40, reps), headers=auth)).json()
        rests.append(body["rest"]["seconds"])
    # The rest after the second of three sets is longer; the others are the usual one.
    assert rests == [150, 150 + 75, 150]

    # The exercise's own choice wins over the profile.
    exercise_id = workout["exercises"][0]["exercise_id"]
    own = (await client.get(f"/api/exercises/{exercise_id}", headers=auth)).json()["settings"]
    await client.put(
        f"/api/exercises/{exercise_id}/settings", json={**own, "last_set_rest": False}, headers=auth
    )
    current = (await client.get("/api/workouts/current", headers=auth)).json()
    second_url = f"/api/workouts/{current['id']}/exercises/{current['exercises'][0]['id']}/sets"
    again = (await client.post(second_url, json=new_set(40, 8), headers=auth)).json()
    assert again["rest"]["seconds"] == 150


async def test_the_warmup_can_be_cut_to_one_set_or_removed_for_an_exercise(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout, sets_url = await start_with_exercise(client, auth)
    for _ in range(3):
        await client.post(sets_url, json=new_set(40, 10), headers=auth)
    await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)

    async def warmups(mode: str | None) -> list[tuple[float, int]]:
        workout, _ = await start_with_exercise(client, auth)
        item = workout["exercises"][0]
        url = f"/api/workouts/{workout['id']}/exercises/{item['id']}/warmup"
        changed = (await client.put(url, json={"mode": mode}, headers=auth)).json()
        rows = changed["exercises"][0]["planned"]
        await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
        return [(r["weight"], r["reps"]) for r in rows if r["type"] == "warmup"]

    assert await warmups(None) == [(20, 8), (30, 4)]
    assert await warmups("one") == [(30, 4)]
    assert await warmups("none") == []


@pytest.mark.parametrize(("left", "code", "weight"), [(2, "raise", 62.5), (0, "limit", 60)])
async def test_a_topped_exercise_says_what_comes_next(
    client: AsyncClient, make_init_data: InitDataFactory, left: int, code: str, weight: float
) -> None:
    auth = headers(make_init_data)
    _, sets_url = await start_with_exercise(client, auth)
    view: Json = {}
    for _ in range(3):
        assert not view or view["next_time"] is None
        body = new_set(60, 12, reps_in_reserve=left)
        view = (await client.post(sets_url, json=body, headers=auth)).json()["exercises"][0]

    assert view["next_time"]["code"] == code
    assert view["next_time"]["weight"] == weight
