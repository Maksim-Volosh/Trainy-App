import importlib.util
from pathlib import Path

import asyncpg
from httpx import AsyncClient

from app.domain.services.schedule import usual_weekdays
from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import exercise_ids, headers

MIGRATION = Path(__file__).parents[2] / "alembic_exp" / "versions" / "x029_programs_by_weekdays.py"


def test_the_usual_weekdays_spread_the_days_over_the_week() -> None:
    assert usual_weekdays(3) == (1, 3, 5)
    assert usual_weekdays(4) == (1, 2, 4, 5)
    assert usual_weekdays(0) == (1,)
    assert usual_weekdays(9) == (1, 2, 3, 4, 5, 6, 7)


async def test_a_ready_made_program_goes_by_weekdays(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    auth = headers(make_init_data)
    catalog = (await client.get("/api/templates/catalog", headers=auth)).json()
    three = next(item for item in catalog if item["days_per_week"] == 3)
    created = await client.post(f"/api/programs/from-catalog/{three['id']}", headers=auth)
    program = created.json()

    assert program["schedule"] == "weekdays"
    assert [day["weekdays"] for day in program["days"]] == [[1], [3], [5]]


async def test_programs_in_a_loop_get_their_weekdays(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    exercise = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    plan = {
        "exercise_id": exercise,
        "scheme": "straight",
        "sets": 3,
        "reps_low": 8,
        "reps_high": 12,
        "rest_seconds": None,
    }
    days = [
        {"id": None, "name": name, "weekdays": weekdays, "exercises": [plan]}
        for name, weekdays in (("А", []), ("Б", []), ("В", [6]))
    ]
    created = await client.post(
        "/api/programs", json={"name": "Круг", "schedule": "rotation", "days": days}, headers=auth
    )
    assert created.status_code == 201

    spec = importlib.util.spec_from_file_location("x029", MIGRATION)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for statement in module.STATEMENTS:
        await database.execute(statement)

    program = (await client.get(f"/api/programs/{created.json()['id']}", headers=auth)).json()
    assert program["schedule"] == "weekdays"
    # The days without weekdays get the usual ones, the day that had its own keeps it.
    assert [day["weekdays"] for day in program["days"]] == [[1], [3], [6]]
