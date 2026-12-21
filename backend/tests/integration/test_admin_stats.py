from datetime import date

import asyncpg
from httpx import AsyncClient

from tests.integration.conftest import OTHER_ID, InitDataFactory
from tests.integration.test_progress_overview import do
from tests.integration.test_workouts import exercise_ids, headers


async def test_only_an_admin_reads_the_statistics(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    user = headers(make_init_data, OTHER_ID)
    for path in ("/api/admin/stats", "/api/admin/people", "/api/admin/access-requests"):
        assert (await client.get(path, headers=user)).status_code == 403


async def test_the_statistics_count_people_and_leave_the_admin_out(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    admin, user = headers(make_init_data), headers(make_init_data, OTHER_ID)
    await client.get("/api/me", headers=admin)
    await client.get("/api/me", headers=user)

    with_me = (await client.get("/api/admin/stats?without_me=false", headers=admin)).json()
    without_me = (await client.get("/api/admin/stats", headers=admin)).json()
    assert with_me["users_total"] == without_me["users_total"] + 1
    assert [s["key"] for s in without_me["funnel"]][:2] == ["registered", "onboarded"]
    assert len(without_me["weekly"]) == 12
    assert without_me["funnel"][-1]["key"] == "second_in_week"
    assert without_me["path_done"] == [] and without_me["path_skipped"] == []

    people = (await client.get("/api/admin/people", headers=admin)).json()
    assert len(people) == without_me["users_total"]
    detail = await client.get(f"/api/admin/people/{people[0]['id']}", headers=admin)
    assert detail.status_code == 200 and len(detail.json()["weeks"]) == 8
    assert (await client.get("/api/admin/people/999999", headers=admin)).status_code == 404


async def test_events_are_kept_and_counted_but_unknown_ones_are_not(
    client: AsyncClient, make_init_data: InitDataFactory
) -> None:
    admin, user = headers(make_init_data), headers(make_init_data, OTHER_ID)
    await client.get("/api/me", headers=user)
    for body in (
        {"name": "app_open"},
        {"name": "onboarding_step", "detail": "2"},
        {"name": "tour_skip"},
        {"name": "something_else"},
    ):
        assert (await client.post("/api/me/events", json=body, headers=user)).status_code == 204

    stats = (await client.get("/api/admin/stats", headers=admin)).json()
    assert stats["daily_opens"][-1]["count"] >= 1
    assert {"key": "2", "count": 1} in stats["onboarding_steps"]
    assert {"key": "tour_skip", "count": 1} in stats["tour"]


async def test_real_time_is_compared_with_the_estimate(
    client: AsyncClient, make_init_data: InitDataFactory, database: asyncpg.Connection
) -> None:
    user, admin = headers(make_init_data, OTHER_ID), headers(make_init_data)
    bench = (await exercise_ids(client, user, "жим штанги лёжа"))[0]
    await do(client, user, bench, date.today(), 40)
    # The test finishes in a blink: pretend the workout took twelve minutes.
    await database.execute(
        "UPDATE workouts SET started_at = now() - interval '12 minutes' WHERE finished_at IS NULL"
        " OR started_at IS NOT NULL"
    )
    stats = (await client.get("/api/admin/stats", headers=admin)).json()
    assert stats["workouts_period"] >= 1 and stats["sets_period"] >= 1
    assert stats["compared_workouts"] >= 1
    assert 10 < stats["real_minutes"] < 14 and stats["planned_minutes"] > 0
    assert stats["avg_minutes"] is not None
    assert stats["exercise_times"] and stats["exercise_times"][0]["count"] >= 1
