import asyncio
from typing import Any

import pytest
from httpx import AsyncClient

from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory

CUSTOM = {
    "name": "Тяга Ёжика",
    "primary_muscles": ["lats"],
    "secondary_muscles": ["biceps", "lats"],
    "equipment": "cable",
    "movement_type": "vertical_pull",
    "is_compound": True,
    "weight_type": "total",
}


@pytest.fixture
def me(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(ALLOWED_ID)}


@pytest.fixture
def other(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(OTHER_ID)}


async def search(client: AsyncClient, headers: dict[str, str], **params: str) -> list[Any]:
    response = await client.get("/api/exercises", params=params, headers=headers)
    assert response.status_code == 200
    return list(response.json())


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("жим гантелей на наклонной", "Жим гантелей на наклонной скамье"),
        ("incline db press", "Жим гантелей на наклонной скамье"),
        ("жим гантелий наклоной", "Жим гантелей на наклонной скамье"),
        ("Late Pulldown Machine", "Тяга верхнего блока в тренажёре"),
        ("пендли", "Тяга штанги Пендлея"),
        ("присед", "Приседания со штангой"),
        ("жим лежа", "Жим штанги лёжа"),
    ],
)
async def test_search(client: AsyncClient, me: dict[str, str], query: str, expected: str) -> None:
    results = await search(client, me, q=query)

    assert results[0]["name"] == expected


async def test_search_returns_both_butterflies(client: AsyncClient, me: dict[str, str]) -> None:
    results = await search(client, me, q="бабочка")

    assert {item["name"] for item in results[:2]} == {
        "Сведение рук в тренажёре (бабочка)",
        "Обратная бабочка",
    }


async def test_search_without_matches(client: AsyncClient, me: dict[str, str]) -> None:
    assert await search(client, me, q="ыыыыы") == []
    assert await search(client, me, q="100%_") == []


async def test_filters(client: AsyncClient, me: dict[str, str]) -> None:
    results = await search(client, me, muscle="biceps", equipment="dumbbell")

    assert results
    assert all("biceps" in item["primary_muscles"] for item in results)
    assert {item["equipment"] for item in results} == {"dumbbell"}


async def test_every_library_exercise_opens(client: AsyncClient, me: dict[str, str]) -> None:
    library = await search(client, me)

    assert len(library) == 107
    for item in library:
        response = await client.get(f"/api/exercises/{item['id']}", headers=me)
        assert response.status_code == 200


async def test_custom_exercise_belongs_to_its_owner(
    client: AsyncClient, me: dict[str, str], other: dict[str, str]
) -> None:
    created = await client.post("/api/exercises", json=CUSTOM, headers=me)
    assert created.status_code == 201
    url = f"/api/exercises/{created.json()['id']}"

    card = (await client.get(url, headers=me)).json()
    assert card["is_custom"] is True
    assert card["secondary_muscles"] == ["biceps"]
    assert card["defaults"] == {"step": 5.0, "rest_seconds": 150, "weight_type": "total"}
    assert (await search(client, me, q="тяга ежика"))[0]["name"] == "Тяга Ёжика"

    assert await search(client, other, q="ежика") == []
    assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.put(url, json=CUSTOM, headers=other)).status_code == 404
    assert (await client.delete(url, headers=other)).status_code == 404

    renamed = CUSTOM | {"name": "Тяга ежа"}
    assert (await client.put(url, json=renamed, headers=me)).status_code == 204
    assert (await client.get(url, headers=me)).json()["name"] == "Тяга ежа"
    assert (await client.delete(url, headers=me)).status_code == 204
    assert (await client.get(url, headers=me)).status_code == 404


async def test_library_cannot_be_changed(client: AsyncClient, me: dict[str, str]) -> None:
    url = f"/api/exercises/{(await search(client, me))[0]['id']}"

    assert (await client.put(url, json=CUSTOM, headers=me)).status_code == 404
    assert (await client.delete(url, headers=me)).status_code == 404


async def test_duplicate_names(client: AsyncClient, me: dict[str, str]) -> None:
    responses = await asyncio.gather(
        *(client.post("/api/exercises", json=CUSTOM, headers=me) for _ in range(5))
    )
    assert sorted(r.status_code for r in responses) == [201, 409, 409, 409, 409]

    second = await client.post("/api/exercises", json=CUSTOM | {"name": "Другое"}, headers=me)
    url = f"/api/exercises/{second.json()['id']}"
    clash = await client.put(url, json=CUSTOM | {"name": "тяга ежика"}, headers=me)
    assert clash.status_code == 409


async def test_settings_are_personal(
    client: AsyncClient, me: dict[str, str], other: dict[str, str]
) -> None:
    url = f"/api/exercises/{(await search(client, me, q='бабочка'))[0]['id']}"
    settings = {"step": 2.5, "rest_seconds": 120, "weight_type": None, "note": " сиденье на 4 "}

    for _ in range(2):  # the second call updates the stored row
        response = await client.put(f"{url}/settings", json=settings, headers=me)
        assert response.status_code == 204

    mine = (await client.get(url, headers=me)).json()["settings"]
    assert mine == settings | {
        "note": "сиденье на 4",
        "last_set_rest": None,
        "even_targets": None,
    }
    theirs = (await client.get(url, headers=other)).json()["settings"]
    assert theirs == dict.fromkeys([*settings, "last_set_rest", "even_targets"])


@pytest.mark.parametrize(
    "change", [{"name": "  "}, {"primary_muscles": []}, {"equipment": "rocket"}]
)
async def test_invalid_exercise(
    client: AsyncClient, me: dict[str, str], change: dict[str, Any]
) -> None:
    response = await client.post("/api/exercises", json=CUSTOM | change, headers=me)

    assert response.status_code == 422


async def test_requires_auth(client: AsyncClient) -> None:
    assert (await client.get("/api/exercises")).status_code == 401


async def test_every_library_exercise_has_steps_mistakes_and_tips(
    client: AsyncClient, me: dict[str, str]
) -> None:
    library = [item for item in await search(client, me, limit="200") if not item["is_custom"]]
    assert library

    for item in library:
        response = await client.get(f"/api/exercises/{item['id']}", headers=me)
        card = response.json()
        assert card["technique"], item["name"]
        assert card["technique_mistakes"], item["name"]
        assert card["technique_tips"], item["name"]


async def test_the_graph_of_an_exercise(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    from tests.integration.test_progress_overview import do
    from tests.integration.test_workouts import exercise_ids, headers

    auth = headers(make_init_data)
    bench = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    empty = await client.get(f"/api/exercises/{bench}/graph", headers=auth)
    assert empty.status_code == 200 and empty.json() == {"points": []}

    from datetime import date, timedelta

    await do(client, auth, bench, date.today() - timedelta(days=7), 40)
    await do(client, auth, bench, date.today(), 50)
    points = (await client.get(f"/api/exercises/{bench}/graph", headers=auth)).json()["points"]
    assert [p["weight"] for p in points] == [40, 50]
    assert points[1]["volume"] == 400 and points[1]["reps"] == 8
    assert points[1]["best_by_reps"] == [{"reps": 8, "weight": 50}]
    assert points[1]["workout_id"] is not None

    assert (await client.get("/api/exercises/999999/graph", headers=auth)).status_code == 404
