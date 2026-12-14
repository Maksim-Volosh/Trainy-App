import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_supersets import start_pair
from tests.integration.test_today import make_program
from tests.integration.test_workouts import TODAY, Json, headers


def url(workout: Json, position: int) -> str:
    return f"/api/workouts/{workout['id']}/exercises/{workout['exercises'][position]['id']}"


async def test_no_time_cuts_the_sets_and_keeps_the_reason(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    planned = workout["exercises"][0]["plan"]["sets"]
    assert workout["exercises"][0]["hardship"] is None

    response = await client.put(
        f"{url(workout, 0)}/hardship",
        json={"reason": "no_time", "sets": planned - 1},
        headers=auth,
    )
    assert response.status_code == 200
    first = response.json()["exercises"][0]
    assert first["hardship"] == "no_time"
    assert first["plan"]["sets"] == planned - 1


async def test_a_reason_alone_leaves_the_sets(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    planned = workout["exercises"][0]["plan"]["sets"]
    response = await client.put(
        f"{url(workout, 0)}/hardship", json={"reason": "sick"}, headers=auth
    )
    first = response.json()["exercises"][0]
    assert first["hardship"] == "sick"
    assert first["plan"]["sets"] == planned


async def test_a_free_workout_keeps_a_named_reason_but_not_a_silent_removal(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    response = await client.delete(f"{url(workout, 1)}?reason=no_energy", headers=auth)
    body = response.json()
    assert len(body["exercises"]) == 1
    assert [r["reason"] for r in body["removed"]] == ["no_energy"]

    silent = await client.delete(url(body, 0), headers=auth)
    assert silent.json()["exercises"] == []
    assert len(silent.json()["removed"]) == 1


async def test_a_skipped_exercise_of_a_program_is_named_with_its_reason(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": days[0]}, headers=auth)
    ).json()
    item = workout["exercises"][0]["id"]
    base = f"/api/workouts/{workout['id']}/exercises/{item}"
    skipped = (await client.delete(f"{base}?reason=no_time", headers=auth)).json()
    assert skipped["exercises"] == []
    assert [(r["exercise_id"], r["reason"]) for r in skipped["removed"]] == [(exercise, "no_time")]

    back = await client.post(
        f"/api/workouts/{workout['id']}/exercises/restore",
        json={"exercise_id": exercise},
        headers=auth,
    )
    assert len(back.json()["exercises"]) == 1
    assert back.json()["removed"] == []


async def test_an_unknown_reason_is_refused(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    response = await client.put(
        f"{url(workout, 0)}/hardship", json={"reason": "bored"}, headers=auth
    )
    assert response.status_code == 422


async def test_the_reason_of_a_skipped_exercise_can_be_told_afterwards(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": days[0]}, headers=auth)
    ).json()
    item = workout["exercises"][0]["id"]
    base = f"/api/workouts/{workout['id']}"
    await client.delete(f"{base}/exercises/{item}", headers=auth)

    named = await client.put(
        f"{base}/removed/{exercise}/reason", json={"reason": "sick"}, headers=auth
    )
    assert [r["reason"] for r in named.json()["removed"]] == ["sick"]


async def test_a_program_day_keeps_a_trace_even_without_a_reason(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    days, exercise = await make_program(client, auth)
    workout = (
        await client.post("/api/workouts", json={"today": TODAY, "day_id": days[0]}, headers=auth)
    ).json()
    skipped = await client.delete(url(workout, 0), headers=auth)
    assert [(r["exercise_id"], r["reason"]) for r in skipped.json()["removed"]] == [
        (exercise, None)
    ]
