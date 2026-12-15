import json
from itertools import product
from pathlib import Path

import pytest

from app.domain.entities.preferences import Area, Experience, Goal, ProfileEntity
from app.domain.services.areas import covers
from app.domain.services.program_templates import COMPOUND, build_program
from tests.unit.library import ENTITIES

LIBRARY = {
    e["slug"]: e
    for e in json.loads((Path(__file__).parents[2] / "alembic/data/library_v1.json").read_text())
}
BARRED = {"ohp", "upright-row", "db-shoulder-press", "machine-shoulder-press"}
COUNT = {30: 4, 45: 5, 60: 6, 90: 7, 120: 7}
CASES = list(
    product(
        (2, 3, 4),
        (Experience.BEGINNER, Experience.ONE_TO_THREE),
        ((), (Area.SHOULDER,), (Area.BACK, Area.KNEE)),
        (30, 60),
    )
)


@pytest.mark.parametrize(("days", "experience", "cautions", "minutes"), CASES)
def test_every_combination(
    days: int, experience: Experience, cautions: tuple[Area, ...], minutes: int
) -> None:
    profile = ProfileEntity(experience=experience, days_per_week=days, minutes=minutes)
    built = build_program(profile, cautions, (), ENTITIES)
    assert len(built.days) == (4 if days >= 4 else days)
    for day in built.days:
        slugs = [e.slug for e in day.exercises]
        assert len(slugs) == len(set(slugs))
        assert len(slugs) == COUNT[minutes]
        assert set(slugs) <= set(LIBRARY)
        if Area.SHOULDER in cautions:
            assert not BARRED & set(slugs)
            assert not any(s.startswith("dips") for s in slugs)
        if Area.BACK in cautions:
            assert not {"squat", "romanian-deadlift", "barbell-row"} & set(slugs)
        if Area.KNEE in cautions:
            assert "bulgarian-split-squat" not in slugs


def test_the_compound_list_agrees_with_the_library() -> None:
    for slug, exercise in LIBRARY.items():
        assert (slug in COMPOUND) == exercise["is_compound"] or slug not in _used()


def _used() -> set[str]:
    found: set[str] = set()
    for days, experience, cautions, minutes in CASES:
        profile = ProfileEntity(experience=experience, days_per_week=days, minutes=minutes)
        found |= {
            e.slug for d in build_program(profile, cautions, (), ENTITIES).days for e in d.exercises
        }
    return found


# The two day template has one lateral raise a week, three sets: the lists are the spec's.
@pytest.mark.parametrize(("days", "experience"), list(product((3, 4), Experience)))
def test_every_main_muscle_gets_four_sets_a_week(days: int, experience: Experience) -> None:
    profile = ProfileEntity(experience=experience, goal=Goal.MUSCLE, days_per_week=days, minutes=60)
    sets: dict[str, int] = {}
    for day in build_program(profile, (), (), ENTITIES).days:
        for item in day.exercises:
            for muscle in LIBRARY[item.slug]["primary_muscles"]:
                sets[muscle] = sets.get(muscle, 0) + item.sets
    assert sets["chest"] >= 4
    assert sets.get("lats", 0) + sets.get("upper_back", 0) >= 4
    for muscle in ("quadriceps", "hamstrings", "side_delt"):
        assert sets[muscle] >= 4, muscle


def test_goal_sets_the_targets_and_experience_the_progression() -> None:
    strength = build_program(ProfileEntity(goal=Goal.STRENGTH), (), (), ENTITIES)
    squat, curl = strength.days[0].exercises[0], strength.days[0].exercises[-1]
    assert (squat.sets, squat.reps_low, squat.reps_high, squat.progression) == (3, 5, 8, "reps")
    assert (curl.reps_low, curl.reps_high) == (8, 12)
    beginner = build_program(
        ProfileEntity(experience=Experience.BEGINNER, goal=Goal.FITNESS), (), (), ENTITIES
    )
    first = beginner.days[0].exercises[0]
    assert first.slug == "leg-press"
    assert (first.sets, first.reps_low, first.reps_high, first.progression) == (2, 10, 15, "every")
    assert [d.name for d in beginner.days] == ["День А", "День Б", "День В"]
    assert beginner.name == "Full Body, 3 дня"


@pytest.mark.parametrize("area", [Area.KNEE, Area.SHOULDER, Area.ELBOW, Area.WRIST, Area.BACK])
@pytest.mark.parametrize("days", [2, 3, 4])
def test_an_excluded_area_has_no_exercise_in_the_program(area: Area, days: int) -> None:
    profile = ProfileEntity(experience=Experience.ONE_TO_THREE, days_per_week=days, minutes=60)
    built = build_program(profile, (), (area,), ENTITIES)
    for day in built.days:
        assert day.exercises
        assert not any(covers(area, ENTITIES[e.slug]) for e in day.exercises)
        assert len({e.slug for e in day.exercises}) == len(day.exercises)


def test_a_bad_knee_swaps_the_squat_for_the_legs_that_are_left() -> None:
    profile = ProfileEntity(experience=Experience.ONE_TO_THREE, days_per_week=3, minutes=60)
    plain = build_program(profile, (), (), ENTITIES)
    spared = build_program(profile, (), (Area.KNEE,), ENTITIES)
    legs = {"hamstrings", "glutes", "calves"}
    for before, after in zip(plain.days, spared.days, strict=True):
        was = {e.slug for e in before.exercises}
        if "squat" in was:
            now = [ENTITIES[e.slug] for e in after.exercises if e.slug not in was]
            assert any(legs & {m.value for m in e.primary_muscles} for e in now)
