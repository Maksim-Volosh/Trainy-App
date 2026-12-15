import json
from pathlib import Path

import pytest

from app.domain.entities.preferences import Area, Experience, Goal, ProfileEntity
from app.domain.services.areas import covers
from app.domain.services.program_catalog import (
    CATALOG,
    build_catalog_program,
    get_catalog_program,
    program_fit,
)
from app.domain.services.training_style import Style
from tests.unit.library import ENTITIES

LIBRARY = {
    e["slug"]
    for e in json.loads((Path(__file__).parents[2] / "alembic/data/library_v1.json").read_text())
}


def _ranked(
    profile: ProfileEntity, days: int | None = None, style: Style | None = None
) -> list[str]:
    scored = sorted(CATALOG, key=lambda p: -program_fit(p, profile, days, style).score)
    return [p.id for p in scored]


def test_every_program_stands_on_exercises_of_the_library() -> None:
    assert 8 <= len(CATALOG) <= 10
    assert len({p.id for p in CATALOG}) == len(CATALOG)
    for program in CATALOG:
        assert len(program.days) in {program.days_per_week, 2, 3}
        for _, line in program.days:
            slugs = [token.partition("@")[0] for token in line.split()]
            assert set(slugs) <= LIBRARY
            assert len(slugs) == len(set(slugs))


def test_a_beginner_with_three_days_gets_an_easy_start_first() -> None:
    profile = ProfileEntity(
        experience=Experience.BEGINNER, goal=Goal.MUSCLE, days_per_week=3, minutes=60
    )
    ranked = _ranked(profile)
    assert ranked[0] == "full3"
    assert ranked.index("ppl") > ranked.index("full3")


def test_an_experienced_lifter_with_six_days_gets_a_big_split_first() -> None:
    profile = ProfileEntity(
        experience=Experience.OVER_THREE, goal=Goal.MUSCLE, days_per_week=6, minutes=90
    )
    assert _ranked(profile)[0] == "ppl"


def test_a_short_time_brings_the_express_program_up() -> None:
    profile = ProfileEntity(
        experience=Experience.UP_TO_YEAR, goal=Goal.FITNESS, days_per_week=3, minutes=30
    )
    ranked = _ranked(profile)
    assert ranked.index("express") < ranked.index("upper-lower")
    express = get_catalog_program("express")
    assert express is not None
    fit = program_fit(express, profile)
    assert {"days", "time", "level", "goal"} <= set(fit.reasons)


def test_the_days_of_the_history_stand_in_for_the_answer() -> None:
    profile = ProfileEntity(experience=Experience.ONE_TO_THREE, days_per_week=2)
    assert _ranked(profile, days=4)[0] in {"upper-lower", "power-size"}


@pytest.mark.parametrize("program", CATALOG, ids=lambda p: p.id)
def test_the_own_target_of_an_exercise_marks_it_custom(program) -> None:  # type: ignore[no-untyped-def]
    built = build_catalog_program(program, ProfileEntity(minutes=90), (Area.KNEE,), (), ENTITIES)
    for day in built.days:
        for row in day.exercises:
            same = (row.sets, row.reps_low, row.reps_high) == (
                program.sets,
                program.reps_low,
                program.reps_high,
            )
            assert row.custom is not same


def test_the_split_of_the_history_brings_the_alike_programs_up() -> None:
    profile = ProfileEntity(experience=Experience.ONE_TO_THREE, goal=Goal.MUSCLE)
    assert _ranked(profile, days=6, style=Style.PPL)[0] == "ppl"
    assert _ranked(profile, days=5, style=Style.BRO_SPLIT)[0] == "bro"
    ppl = get_catalog_program("ppl")
    assert ppl is not None
    assert "history" in program_fit(ppl, profile, 6, Style.PPL).reasons
    assert "history" not in program_fit(ppl, profile, 6, Style.FULL_BODY).reasons


@pytest.mark.parametrize("program", CATALOG, ids=lambda p: p.id)
@pytest.mark.parametrize("area", [Area.KNEE, Area.SHOULDER, Area.ELBOW, Area.WRIST, Area.BACK])
def test_an_excluded_area_has_no_exercise_in_a_ready_program(program, area) -> None:  # type: ignore[no-untyped-def]
    built = build_catalog_program(program, ProfileEntity(minutes=90), (), (area,), ENTITIES)
    for day in built.days:
        assert not any(covers(area, ENTITIES[row.slug]) for row in day.exercises)
