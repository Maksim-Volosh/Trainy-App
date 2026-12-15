import re
from pathlib import Path

import pytest
from httpx import AsyncClient

from app.core.config import Settings
from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory
from tests.integration.test_exercises import CUSTOM

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100


@pytest.fixture
def me(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(ALLOWED_ID)}


@pytest.fixture
def other(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(OTHER_ID)}


@pytest.fixture(autouse=True)
def image_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, settings: Settings) -> Path:
    monkeypatch.setattr(settings, "exercise_image_dir", str(tmp_path))
    return tmp_path


def count(directory: Path) -> int:
    return len(list(directory.iterdir()))


async def make(client: AsyncClient, headers: dict[str, str]) -> int:
    response = await client.post("/api/exercises", json=CUSTOM, headers=headers)
    assert response.status_code == 201
    return int(response.json()["id"])


async def test_own_picture_is_set_served_replaced_and_removed(
    client: AsyncClient, me: dict[str, str], image_dir: Path
) -> None:
    exercise_id = await make(client, me)
    put = await client.put(f"/api/exercises/{exercise_id}/image", content=JPEG, headers=me)
    assert put.status_code == 204
    card = (await client.get(f"/api/exercises/{exercise_id}", headers=me)).json()
    (url,) = card["images"]
    assert re.fullmatch(r"/api/exercise-images/[\w-]{43}\.jpg", url)
    # Open for a plain image tag, without the header of the app.
    served = await client.get(url)
    assert served.status_code == 200
    assert served.content == JPEG
    assert count(image_dir) == 1

    await client.put(f"/api/exercises/{exercise_id}/image", content=JPEG + b"1", headers=me)
    assert count(image_dir) == 1  # the old file is gone
    assert (await client.get(url)).status_code == 404

    assert (
        await client.delete(f"/api/exercises/{exercise_id}/image", headers=me)
    ).status_code == 204
    assert count(image_dir) == 0
    card = (await client.get(f"/api/exercises/{exercise_id}", headers=me)).json()
    assert card["images"] == []


async def test_not_a_jpeg_or_too_big_is_refused(client: AsyncClient, me: dict[str, str]) -> None:
    exercise_id = await make(client, me)
    for body in (b"hello", b"\xff\xd8\xff" + b"0" * 700_000):
        response = await client.put(f"/api/exercises/{exercise_id}/image", content=body, headers=me)
        assert response.status_code == 422


async def test_only_the_owner_sets_a_picture(
    client: AsyncClient, me: dict[str, str], other: dict[str, str]
) -> None:
    exercise_id = await make(client, me)
    assert (
        await client.put(f"/api/exercises/{exercise_id}/image", content=JPEG, headers=other)
    ).status_code == 404
    listed = (await client.get("/api/exercises", headers=me)).json()
    library = next(item["id"] for item in listed if item["id"] != exercise_id)
    assert (
        await client.put(f"/api/exercises/{library}/image", content=JPEG, headers=me)
    ).status_code == 404


async def test_deleting_the_exercise_deletes_the_file(
    client: AsyncClient, me: dict[str, str], image_dir: Path
) -> None:
    exercise_id = await make(client, me)
    await client.put(f"/api/exercises/{exercise_id}/image", content=JPEG, headers=me)
    assert (await client.delete(f"/api/exercises/{exercise_id}", headers=me)).status_code == 204
    assert count(image_dir) == 0


async def test_deleting_the_account_deletes_the_files(
    client: AsyncClient, me: dict[str, str], image_dir: Path
) -> None:
    exercise_id = await make(client, me)
    await client.put(f"/api/exercises/{exercise_id}/image", content=JPEG, headers=me)
    assert (await client.delete("/api/me", headers=me)).status_code == 204
    assert count(image_dir) == 0
