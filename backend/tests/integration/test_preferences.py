import csv
import io

import asyncpg
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.container import Container
from app.main import create_app
from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory
from tests.integration.test_workouts import (
    FakeMessenger,
    headers,
    new_set,
    start_with_exercise,
)


async def test_settings_start_with_defaults_and_are_saved(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    body = (await client.get("/api/settings", headers=auth)).json()
    assert body["vibration"]
    assert body["rest_compound_seconds"] is None
    assert body["default_rest_compound"] == 150

    changed = body | {
        "adjust": False,
        "rest_compound_seconds": 180,
        "muscle_targets": {"chest": 10},
    }
    assert (await client.put("/api/settings", json=changed, headers=auth)).status_code == 204
    saved = (await client.get("/api/settings", headers=auth)).json()
    assert saved["muscle_targets"] == {"chest": 10}
    assert not saved["adjust"]

    other = await client.get("/api/settings", headers=headers(make_init_data, OTHER_ID))
    assert other.json()["adjust"]

    workout, sets_url = await start_with_exercise(client, auth)
    logged = (await client.post(sets_url, json=new_set(), headers=auth)).json()
    assert logged["rest"]["seconds"] == 180
    assert logged["exercises"][0]["adjustment"] is None
    assert workout["exercises"][0]["rest_seconds"] == 180


async def test_the_questionnaire_is_optional_and_saved(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    empty = (await client.get("/api/profile", headers=auth)).json()
    assert not empty["onboarded"]
    assert empty["exercises_with_history"] == 0
    answers = {"goal": "muscle", "body_weight": 78.5, "onboarded": True}
    assert (await client.put("/api/profile", json=answers, headers=auth)).status_code == 204
    saved = (await client.get("/api/profile", headers=auth)).json()
    assert saved["goal"] == "muscle"
    assert saved["body_weight"] == 78.5
    assert saved["experience"] is None
    assert saved["hints_seen"] == []


async def test_export_sends_a_file_with_every_set(
    settings: Settings, database: asyncpg.Connection, make_init_data: InitDataFactory
) -> None:
    messenger = FakeMessenger()
    app = create_app()
    app.state.container = Container(settings, messenger)
    auth = headers(make_init_data)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        _, sets_url = await start_with_exercise(client, auth)
        await client.post(sets_url, json=new_set(40, 10, note="=1+1"), headers=auth)
        assert (await client.post("/api/export", headers=auth)).status_code == 204
    await app.state.container.close()

    telegram_id, name, content = messenger.files[0]
    assert telegram_id == ALLOWED_ID
    assert name.endswith(".csv")
    rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    assert rows[0]["weight_kg"] == "40"
    assert rows[0]["set"] == "1"
    assert rows[0]["note"] == "'=1+1"


async def test_read_lessons_are_kept_without_repeats_and_start_empty(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    body = (await client.get("/api/coach-settings", headers=auth)).json()
    assert body["lessons_read"] == []
    body["lessons_read"] = ["growth", "rest", "growth"]
    assert (await client.put("/api/coach-settings", json=body, headers=auth)).status_code == 204
    saved = (await client.get("/api/coach-settings", headers=auth)).json()
    assert saved["lessons_read"] == ["growth", "rest"]
    body["lessons_read"] = ["x" * 40]
    assert (await client.put("/api/coach-settings", json=body, headers=auth)).status_code == 422
