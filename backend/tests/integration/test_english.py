import pytest
from httpx import AsyncClient

from tests.integration.conftest import ALLOWED_ID, InitDataFactory


@pytest.fixture
def me(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(ALLOWED_ID)}


async def names(client: AsyncClient, headers: dict[str, str], query: str) -> list[str]:
    response = await client.get("/api/exercises", params={"q": query}, headers=headers)
    assert response.status_code == 200
    return [item["name"] for item in response.json()]


async def test_library_names_follow_the_language_of_the_interface(
    client: AsyncClient, me: dict[str, str]
) -> None:
    russian = await names(client, me, "Жим штанги лёжа")
    english = await names(client, {**me, "X-Language": "en"}, "Barbell Bench Press - Medium Grip")
    assert "Жим штанги лёжа" in russian
    assert english
    assert english[0] != russian[0] or english[0].startswith("Barbell")
    assert english[0] == "Barbell Bench Press - Medium Grip"


async def test_the_english_name_is_found_in_either_language(
    client: AsyncClient, me: dict[str, str]
) -> None:
    # The English names are aliases: they find the exercise in a Russian interface too.
    assert "Жим штанги лёжа" in await names(client, me, "Barbell Bench Press - Medium Grip")


async def test_an_exercise_without_an_english_name_keeps_the_russian_one(
    client: AsyncClient, me: dict[str, str]
) -> None:
    custom = {
        "name": "Моё упражнение",
        "primary_muscles": ["lats"],
        "secondary_muscles": [],
        "equipment": "cable",
        "movement_type": "vertical_pull",
        "is_compound": True,
        "weight_type": "total",
    }
    assert (await client.post("/api/exercises", json=custom, headers=me)).status_code == 201
    assert "Моё упражнение" in await names(client, {**me, "X-Language": "en"}, "Моё")
