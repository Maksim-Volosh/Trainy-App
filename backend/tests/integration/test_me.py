import asyncio

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import ALLOWED_ID, InitDataFactory


async def test_allowed_user_is_greeted_and_stored(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    response = await client.get("/api/me", headers={"X-Init-Data": make_init_data(ALLOWED_ID)})

    assert response.status_code == 200
    assert response.json() == {"first_name": "Макс", "is_admin": True}
    assert await database.fetchval("SELECT telegram_id FROM users") == ALLOWED_ID


async def test_stranger_is_refused_and_not_stored(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    response = await client.get("/api/me", headers={"X-Init-Data": make_init_data(7)})

    assert response.status_code == 403
    assert await database.fetchval("SELECT count(*) FROM users") == 0


async def test_missing_init_data(client: AsyncClient) -> None:
    response = await client.get("/api/me")

    assert response.status_code == 401


async def test_parallel_first_requests_create_one_user(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    headers = {"X-Init-Data": make_init_data(ALLOWED_ID)}

    responses = await asyncio.gather(*(client.get("/api/me", headers=headers) for _ in range(10)))

    assert [response.status_code for response in responses] == [200] * 10
    assert await database.fetchval("SELECT count(*) FROM users") == 1


async def test_name_follows_telegram(client: AsyncClient, make_init_data: InitDataFactory) -> None:
    await client.get("/api/me", headers={"X-Init-Data": make_init_data(ALLOWED_ID, "Макс")})

    headers = {"X-Init-Data": make_init_data(ALLOWED_ID, "Максим")}
    response = await client.get("/api/me", headers=headers)

    assert response.json() == {"first_name": "Максим", "is_admin": True}
