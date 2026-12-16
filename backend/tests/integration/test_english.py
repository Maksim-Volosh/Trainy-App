import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings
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


async def test_ready_programs_speak_english_and_are_taken_in_english(
    client: AsyncClient, me: dict[str, str]
) -> None:
    english = {**me, "X-Language": "en"}
    await client.put(
        "/api/profile",
        json={"experience": "beginner", "goal": "muscle", "days_per_week": 3, "minutes": 60},
        headers=me,
    )
    catalog = (await client.get("/api/templates/catalog", headers=english)).json()
    text = " ".join(f"{c['name']} {c['tagline']} {c['why']}" for c in catalog)
    days = [d["name"] for c in catalog for d in c["days"]]
    assert not any("а" <= ch.lower() <= "я" for ch in text + " ".join(days))
    created = await client.post("/api/programs/from-catalog/full3", headers=english)
    assert created.status_code == 201
    assert [d["name"] for d in created.json()["days"]] == ["Day A", "Day B", "Day C"]
    russian = (await client.get("/api/templates/catalog", headers=me)).json()
    assert any("День А" in [d["name"] for d in c["days"]] for c in russian)


async def test_the_app_tells_the_bot_its_language(
    client: AsyncClient, me: dict[str, str], settings: Settings
) -> None:
    async def stored() -> str | None:
        engine = create_async_engine(settings.database_url)
        async with engine.connect() as connection:
            query = text("SELECT language FROM users WHERE telegram_id = :id")
            language = await connection.scalar(query, {"id": ALLOWED_ID})
        await engine.dispose()
        return None if language is None else str(language)

    await client.get("/api/exercises", headers={**me, "X-Language": "en"})
    assert await stored() == "en"
    await client.get("/api/exercises", headers={**me, "X-Language": "xx"})
    assert await stored() == "en"
    await client.get("/api/exercises", headers={**me, "X-Language": "ru"})
    assert await stored() == "ru"
