import asyncio
import json

import asyncpg
from httpx import AsyncClient

from app.domain.services.consent import CONSENT_VERSION
from tests.integration.conftest import ALLOWED_ID, InitDataFactory


async def test_allowed_user_is_greeted_and_stored(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    response = await client.get("/api/me", headers={"X-Init-Data": make_init_data(ALLOWED_ID)})

    assert response.status_code == 200
    assert response.json() == {
        "first_name": "Макс",
        "is_admin": True,
        "consent_required": True,
        "consent_version": CONSENT_VERSION,
    }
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

    assert response.json() == {
        "first_name": "Максим",
        "is_admin": True,
        "consent_required": True,
        "consent_version": CONSENT_VERSION,
    }


ALL = {"terms": True, "privacy": True, "health": True, "age": True}


async def test_consent_is_asked_until_every_item_is_agreed(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    headers = {"X-Init-Data": make_init_data(ALLOWED_ID)}

    for missing in ALL:
        body = {"version": CONSENT_VERSION, **ALL, missing: False}
        assert (await client.post("/api/me/consent", json=body, headers=headers)).status_code == 422
    stale = {"version": "1999-01-01", **ALL}
    assert (await client.post("/api/me/consent", json=stale, headers=headers)).status_code == 422
    assert (await client.get("/api/me", headers=headers)).json()["consent_required"] is True
    assert await database.fetchval("SELECT consent FROM users") is None

    body = {"version": CONSENT_VERSION, **ALL}
    assert (await client.post("/api/me/consent", json=body, headers=headers)).status_code == 204

    assert (await client.get("/api/me", headers=headers)).json()["consent_required"] is False
    saved = json.loads(await database.fetchval("SELECT consent FROM users"))
    assert saved["version"] == CONSENT_VERSION
    assert saved["items"] == ["terms", "privacy", "health", "age"]
    assert saved["accepted_at"]
    assert saved["history"] == []


async def test_new_version_of_the_documents_asks_again_and_keeps_the_old_answer(
    client: AsyncClient, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    headers = {"X-Init-Data": make_init_data(ALLOWED_ID)}
    body = {"version": CONSENT_VERSION, **ALL}
    await client.post("/api/me/consent", json=body, headers=headers)
    await database.execute(
        "UPDATE users SET consent = jsonb_set(consent, '{version}', '\"2020-01-01\"')"
    )

    assert (await client.get("/api/me", headers=headers)).json()["consent_required"] is True

    await client.post("/api/me/consent", json=body, headers=headers)
    saved = json.loads(await database.fetchval("SELECT consent FROM users"))
    assert [entry["version"] for entry in saved["history"]] == ["2020-01-01"]
    assert (await client.get("/api/me", headers=headers)).json()["consent_required"] is False
