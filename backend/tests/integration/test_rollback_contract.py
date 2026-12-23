"""After going back to `main` it must be able to read everything written here.

`main` turns these columns into enums and passes the keys of `users.settings` to a
dataclass, so an unknown value there breaks it. The lists are copied from `main`
on purpose: they must not follow the code of this branch.
"""

import json

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import InitDataFactory
from tests.integration.test_workouts import TODAY, exercise_ids, headers, new_set

MAIN_COLUMN_VALUES = {
    ("sets", "type"): {"work", "warmup", "drop", "failure"},
    ("workouts", "source"): {"program", "empty", "import"},
    ("workouts", "felt_easier"): {"yes", "no", "as_usual"},
    ("workouts", "break_reason"): {"rest", "busy", "sick", "injury"},
    ("workout_exercises", "replace_reason"): {"busy", "missing", "discomfort", "preference"},
    ("programs", "schedule"): {"rotation", "weekdays"},
    ("programs", "scheme"): {"straight", "pyramid"},
    ("programs", "progression"): {"reps", "every"},
    ("program_exercises", "scheme"): {"straight", "pyramid"},
    ("program_exercises", "progression"): {"reps", "every"},
}
MAIN_SETTINGS_KEYS = {
    "vibration",
    "bot_messages",
    "rest_compound_seconds",
    "rest_isolation_seconds",
    "rest_warmup_seconds",
    "reserve",
    "breaks",
    "adjust",
    "plateau",
    "muscle_counter",
    "muscle_targets",
}
MAIN_PROFILE_KEYS = {
    "experience",
    "goal",
    "days_per_week",
    "minutes",
    "sex",
    "birth_year",
    "height_cm",
    "body_weight",
    "onboarded",
    "hints_seen",
}
COACH = {
    "cautions": ["shoulder"],
    "reserve_mode": "always",
    "keep_awake": False,
    "first_weight_help": True,
    "readiness": False,
    "seen_whats_new": True,
    "pair_rest_seconds": 120,
    "bar_weight": 15.0,
    "smallest_plate": 2.5,
    "accent": "violet",
    "blue_cups": False,
}


async def test_everything_written_here_can_be_read_by_main(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    exercise = (await exercise_ids(client, auth, "жим штанги лёжа"))[0]
    program = await client.post(
        "/api/programs",
        json={
            "name": "Программа",
            "schedule": "rotation",
            "days": [
                {
                    "id": None,
                    "name": "Грудь",
                    "weekdays": [],
                    "exercises": [
                        {
                            "exercise_id": exercise,
                            "scheme": "straight",
                            "sets": 3,
                            "reps_low": 5,
                            "reps_high": 8,
                            "rest_seconds": None,
                        }
                    ],
                }
            ],
        },
        headers=auth,
    )
    settings = (await client.get("/api/settings", headers=auth)).json()
    assert (await client.put("/api/settings", json=settings, headers=auth)).status_code == 204
    profile = (await client.get("/api/profile", headers=auth)).json()
    profile["onboarded"] = True
    assert (await client.put("/api/profile", json=profile, headers=auth)).status_code == 204
    assert (await client.put("/api/coach-settings", json=COACH, headers=auth)).status_code == 204

    workout = (
        await client.post(
            "/api/workouts",
            json={
                "today": TODAY,
                "day_id": program.json()["days"][0]["id"],
                "break_reason": "injury",
            },
            headers=auth,
        )
    ).json()
    base = f"/api/workouts/{workout['id']}/exercises/{workout['exercises'][0]['id']}"
    logged = await client.post(f"{base}/sets", json=new_set(), headers=auth)
    assert logged.status_code == 200
    similar = (await client.get(f"{base}/replacements", headers=auth)).json()
    replaced = await client.post(
        f"{base}/replace",
        json={"exercise_id": similar[0]["id"], "reason": "discomfort"},
        headers=auth,
    )
    assert replaced.status_code == 200
    finished = await client.post(f"/api/workouts/{workout['id']}/finish", headers=auth)
    assert finished.status_code == 200

    for (table, column), allowed in MAIN_COLUMN_VALUES.items():
        rows = await database.fetch(f"SELECT DISTINCT {column} FROM {table}")
        written = {row[column] for row in rows} - {None}
        assert written <= allowed, f"{table}.{column}: {written - allowed}"
    user = await database.fetchrow("SELECT settings, profile, coach FROM users")
    assert set(json.loads(user["settings"])) <= MAIN_SETTINGS_KEYS
    assert set(json.loads(user["profile"])) <= MAIN_PROFILE_KEYS
    assert json.loads(user["coach"])["cautions"] == ["shoulder"]


async def test_coach_settings_survive_saving_the_old_ones_and_tolerate_unknown_values(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    auth = headers(make_init_data)
    defaults = (await client.get("/api/coach-settings", headers=auth)).json()
    assert defaults["reserve_mode"] == "auto"
    assert defaults["cautions"] == []

    await client.put("/api/coach-settings", json=COACH, headers=auth)
    settings = (await client.get("/api/settings", headers=auth)).json()
    await client.put("/api/settings", json=settings, headers=auth)
    saved = (await client.get("/api/coach-settings", headers=auth)).json()
    assert saved == {
        **COACH,
        "excluded": [],
        "secondary_muscles": False,
        "reminder": False,
        "reminder_hour": 18,
        "timezone": None,
        "accents": [],
        "weekly_summary": True,
        "progress_messages": True,
        "summary_day": 7,
        "summary_hour": 19,
        "weigh_reminder": True,
        "last_set_rest": False,
        "last_set_rest_seconds": 60,
        "last_set_rest_declined": False,
        "terms_accepted_at": None,
        "lessons_read": [],
        "even_targets": False,
    }

    unknown = {"cautions": ["knee", "tail"], "reserve_mode": "sometimes", "later": 1}
    await database.execute("UPDATE users SET coach = $1", json.dumps(unknown))
    read = (await client.get("/api/coach-settings", headers=auth)).json()
    assert read == {**defaults, "cautions": ["knee"]}
