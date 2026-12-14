import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_supersets import start_pair
from tests.integration.test_workouts import Json, headers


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


async def test_a_removed_exercise_keeps_its_reason_and_can_come_back(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    gone = workout["exercises"][1]
    response = await client.delete(f"{url(workout, 1)}?reason=no_energy", headers=auth)
    assert response.status_code == 200
    body = response.json()
    assert len(body["exercises"]) == 1
    assert [r["exercise_id"] for r in body["removed"]] == [gone["exercise_id"]]

    back = await client.post(
        f"/api/workouts/{workout['id']}/exercises/restore",
        json={"exercise_id": gone["exercise_id"]},
        headers=auth,
    )
    assert len(back.json()["exercises"]) == 2


async def test_an_unknown_reason_is_refused(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    workout = await start_pair(client, auth)
    response = await client.put(
        f"{url(workout, 0)}/hardship", json={"reason": "bored"}, headers=auth
    )
    assert response.status_code == 422
