import asyncio
from typing import Any

import asyncpg
import pytest
from httpx import AsyncClient

from tests.integration.conftest import ALLOWED_ID, OTHER_ID, InitDataFactory

HEADER = "Date,Exercise,Category,Weight,Weight Unit,Reps,Distance,Distance Unit,Time,Comment\n"
# The curl is done in two parts around the press, as in a real log.
FIRST_DAY = (
    "2024-11-05,Barbell Curl,Biceps,20.0,kgs,12,,,,\n"
    "2024-11-05,Flat Barbell Bench Press,Chest,40.0,kgs,10,,,,\n"
    "2024-11-05,Barbell Curl,Biceps,20.0,kgs,12,,,,previous record\n"
    "2024-11-05,Мой тренажёр,Back,50.0,kgs,8,,,,\n"
)
SECOND_DAY = "2024-11-08,Barbell Curl,Biceps,22.5,kgs,10,,,,\n"


@pytest.fixture
def me(make_init_data: InitDataFactory) -> dict[str, str]:
    return {"X-Init-Data": make_init_data(ALLOWED_ID)}


async def upload(client: AsyncClient, headers: dict[str, str], lines: str) -> dict[str, Any]:
    body = {"filename": "export.csv", "content": HEADER + lines}
    response = await client.post("/api/imports", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return dict(response.json())


def choices_of(preview: dict[str, Any]) -> dict[str, Any]:
    return {
        "choices": [
            {"name": match["name"], "exercise_id": match["exercise_id"]}
            for match in preview["matches"]
        ]
    }


async def apply(
    client: AsyncClient, headers: dict[str, str], preview: dict[str, Any]
) -> dict[str, Any]:
    url = f"/api/imports/{preview['id']}/apply"
    response = await client.post(url, json=choices_of(preview), headers=headers)
    assert response.status_code == 200, response.text
    return dict(response.json())


async def test_preview_matches_names(client: AsyncClient, me: dict[str, str]) -> None:
    preview = await upload(client, me, FIRST_DAY + SECOND_DAY)

    assert (preview["workouts"], preview["sets"]) == (2, 5)
    assert (preview["first_day"], preview["last_day"]) == ("2024-11-05", "2024-11-08")
    matches = {match["name"]: match for match in preview["matches"]}
    assert matches["Barbell Curl"]["confidence"] == "exact"
    assert matches["Flat Barbell Bench Press"]["confidence"] == "exact"
    assert matches["Мой тренажёр"]["exercise_id"] is None
    pending = await client.get("/api/imports/pending", headers=me)
    assert pending.json() == preview


async def test_import_and_history(client: AsyncClient, me: dict[str, str]) -> None:
    preview = await upload(client, me, FIRST_DAY + SECOND_DAY)

    assert await apply(client, me, preview) == {
        "added_workouts": 2,
        "added_sets": 5,
        "duplicate_sets": 0,
        "created_exercises": 1,
    }
    assert (await client.get("/api/imports/pending", headers=me)).json() is None

    library = (await client.get("/api/exercises", headers=me)).json()
    done = [item for item in library if item["is_done"]]
    assert library[: len(done)] == done
    assert {item["name"] for item in done} == {
        "Подъём штанги на бицепс",
        "Жим штанги лёжа",
        "Мой тренажёр",
    }
    curl = next(item for item in done if item["name"] == "Подъём штанги на бицепс")
    history = (await client.get(f"/api/exercises/{curl['id']}", headers=me)).json()["history"]
    assert [(e["performed_on"], [s["reps"] for s in e["sets"]]) for e in history] == [
        ("2024-11-08", [10]),
        ("2024-11-05", [12, 12]),
    ]
    assert history[1]["sets"][1]["note"] == "previous record"


async def test_repeated_import_adds_only_new_lines(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    await apply(client, me, await upload(client, me, FIRST_DAY))

    report = await apply(client, me, await upload(client, me, FIRST_DAY + SECOND_DAY))

    assert report == {
        "added_workouts": 1,
        "added_sets": 1,
        "duplicate_sets": 4,
        "created_exercises": 0,
    }
    assert await database.fetchval("SELECT count(*) FROM sets") == 5


async def test_another_choice_on_repeat_does_not_copy_history(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    await apply(client, me, await upload(client, me, SECOND_DAY))
    preview = await upload(client, me, SECOND_DAY)
    preview["matches"][0]["exercise_id"] += 1

    report = await apply(client, me, preview)

    assert report["added_sets"] == 0
    assert await database.fetchval("SELECT count(*) FROM workout_exercises") == 1


async def test_parallel_apply_does_not_duplicate(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    preview = await upload(client, me, FIRST_DAY)

    reports = await asyncio.gather(*(apply(client, me, preview) for _ in range(5)))

    assert sorted(report["added_sets"] for report in reports) == [0, 0, 0, 0, 4]
    assert await database.fetchval("SELECT count(*) FROM workouts") == 1
    assert await database.fetchval("SELECT count(*) FROM sets") == 4


async def test_exercise_with_history_cannot_be_deleted(
    client: AsyncClient, me: dict[str, str]
) -> None:
    await apply(client, me, await upload(client, me, FIRST_DAY))
    own = next(
        item
        for item in (await client.get("/api/exercises", headers=me)).json()
        if item["is_custom"]
    )

    response = await client.delete(f"/api/exercises/{own['id']}", headers=me)

    assert response.status_code == 409


async def test_import_is_private(
    client: AsyncClient, me: dict[str, str], make_init_data: InitDataFactory
) -> None:
    other = {"X-Init-Data": make_init_data(OTHER_ID)}
    preview = await upload(client, me, SECOND_DAY)

    assert (await client.get("/api/imports/pending", headers=other)).json() is None
    url = f"/api/imports/{preview['id']}/apply"
    response = await client.post(url, json=choices_of(preview), headers=other)
    assert response.status_code == 404


async def test_incomplete_choices_import_nothing(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    preview = await upload(client, me, FIRST_DAY)

    url = f"/api/imports/{preview['id']}/apply"
    response = await client.post(url, json={"choices": []}, headers=me)

    assert response.status_code == 422
    assert await database.fetchval("SELECT count(*) FROM sets") == 0


async def test_wrong_file_is_not_stored(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    body = {"filename": "notes.csv", "content": "a,b\n1,2\n"}

    response = await client.post("/api/imports", json=body, headers=me)

    assert response.status_code == 422
    assert await database.fetchval("SELECT count(*) FROM imports") == 0


async def test_adductors(client: AsyncClient, me: dict[str, str]) -> None:
    response = await client.get("/api/exercises", params={"muscle": "adductors"}, headers=me)

    assert [item["name"] for item in response.json()] == ["Сведение ног в тренажёре"]


async def test_card_suggests_the_next_weight(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    # All three planned sets at the top of the range add weight.
    await apply(client, me, await upload(client, me, SECOND_DAY.replace(",10,", ",15,") * 3))
    done = (await client.get("/api/exercises", headers=me)).json()[0]
    url = f"/api/exercises/{done['id']}?today=2024-11-10"

    suggestion = (await client.get(url, headers=me)).json()["suggestion"]

    assert (suggestion["weight"], suggestion["previous_weight"]) == (25.0, 22.5)
    assert [reason["code"] for reason in suggestion["reasons"]] == ["top_reached"]
    assert await database.fetchval("SELECT count(*) FROM suggestions") == 0

    later = (await client.get(url.replace("2024-11-10", "2025-03-10"), headers=me)).json()
    assert later["suggestion"]["flags"] == ["after_break"]
    assert later["suggestion"]["weight"] == 20.0


async def test_card_without_history(
    client: AsyncClient, me: dict[str, str], database: asyncpg.Connection
) -> None:
    first = (await client.get("/api/exercises", headers=me)).json()[0]

    suggestion = (await client.get(f"/api/exercises/{first['id']}", headers=me)).json()[
        "suggestion"
    ]

    assert suggestion["weight"] is None
    assert suggestion["flags"] == ["low_data"]
    assert await database.fetchval("SELECT count(*) FROM suggestions") == 0


async def test_names_from_other_apps_match_exactly(client: AsyncClient, me: dict[str, str]) -> None:
    slugs = {
        "Lever Seated Shoulder Press": "machine-shoulder-press",
        "Iso-Lateral Row (Machine)": "hammer-row",
        "Skullcrusher (Barbell)": "skull-crusher",
        "Lever Lateral Pulldown": "machine-pulldown",
        "EZ-bar Biceps Curl": "ez-curl",
        "Lever Seated Fly": "pec-deck",
        "Lever Total Abdominal Crunch": "machine-crunch",
        "Cable Triceps Pushdown": "bar-pushdown",
        "Weighted Tricep Dips": "dips-triceps",
        "Lever Narrow Grip Seated Row": "hammer-row",
        "Straight Back Seated Row": "cable-row",
        "Pulldown": "lat-pulldown",
    }
    lines = "".join(f"2024-11-05,{name},Other,20.0,kgs,10,,,,\n" for name in slugs)
    preview = await upload(client, me, lines)

    for match in preview["matches"]:
        assert match["confidence"] == "exact", match["name"]
        found = await client.get(f"/api/exercises/{match['exercise_id']}", headers=me)
        assert found.json()["slug"] == slugs[match["name"]]
