"""Cutting a day of the program down to the time the user has (spec 5.2)."""

from dataclasses import replace

from app.engine.config import EngineConfig
from app.engine.day_plan import (
    DayItem,
    estimate_minutes,
    estimate_seconds,
    shorten,
    time_factor,
)

CONFIG = EngineConfig()


def compound(key: int, muscle: str, *secondary: str, priority: bool | None = None) -> DayItem:
    return DayItem(key, 3, 150, 2, True, priority, (muscle,), secondary)


def isolation(key: int, muscle: str, priority: bool | None = None) -> DayItem:
    return DayItem(key, 3, 90, 0, False, priority, (muscle,), ())


BENCH, ROW, SQUAT, RAISE, CURL, PUSHDOWN = range(6)
DAY = (
    compound(BENCH, "chest", "triceps", "front_delt"),
    compound(ROW, "lats", "biceps"),
    compound(SQUAT, "quads", "glutes"),
    isolation(RAISE, "side_delt"),
    isolation(CURL, "biceps"),
    isolation(PUSHDOWN, "triceps"),
)


def test_the_estimate_counts_sets_rest_transitions_and_warmups() -> None:
    assert estimate_minutes(DAY, CONFIG) == 54


def test_enough_time_changes_nothing() -> None:
    plan = shorten(DAY, 60, CONFIG)
    assert plan.items == DAY
    assert plan.removed == () and plan.fits and plan.minutes == 54


def test_cheap_cuts_come_first() -> None:
    plan = shorten(DAY, 45, CONFIG)
    assert [i.warmups for i in plan.items] == [1, 1, 1, 0, 0, 0]
    assert [i.rest_seconds for i in plan.items] == [120, 120, 120, 75, 75, 75]
    # The pair of arm exercises fits the time with all its sets.
    assert [i.sets for i in plan.items] == [3, 3, 3, 3, 3, 3]
    assert plan.removed == () and plan.minutes == 44


def test_repeated_isolation_goes_before_the_sets_of_the_main_lifts() -> None:
    plan = shorten(DAY, 30, CONFIG)
    assert [i.key for i in plan.items] == [BENCH, ROW, SQUAT, RAISE]
    assert [i.key for i in plan.removed] == [CURL, PUSHDOWN]
    assert [i.sets for i in plan.items] == [3, 3, 2, 2]
    assert plan.fits and plan.minutes == 29


def test_the_main_exercises_are_never_removed() -> None:
    plan = shorten(DAY, 5, CONFIG)
    assert [i.key for i in plan.items] == [BENCH, ROW, SQUAT]
    assert [i.sets for i in plan.items] == [2, 2, 2]
    assert not plan.fits and plan.minutes > 5


def test_the_user_marks_what_is_main() -> None:
    day = (*DAY[:5], isolation(PUSHDOWN, "triceps", priority=True))
    plan = shorten(day, 5, CONFIG)
    assert PUSHDOWN in [i.key for i in plan.items]
    unmarked = (compound(BENCH, "chest"), isolation(CURL, "biceps", priority=False))
    assert [i.key for i in shorten(unmarked, 5, CONFIG).removed] == [CURL]


def test_a_shorter_rest_of_the_user_is_kept() -> None:
    day = (DayItem(0, 3, 60, 0, True, None, ("chest",), ()),)
    assert shorten(day, 1, CONFIG).items[0].rest_seconds == 60


def test_less_time_never_gives_a_longer_workout() -> None:
    minutes = [shorten(DAY, budget, CONFIG).minutes for budget in range(60, 4, -1)]
    assert minutes == sorted(minutes, reverse=True)


def test_the_personal_factor_needs_three_workouts_and_has_limits() -> None:
    assert time_factor([2.0, 2.0], CONFIG) == 1
    assert time_factor([1.1, 1.2, 1.3], CONFIG) == 1.2
    assert time_factor([3, 3, 3], CONFIG) == 1.5
    assert time_factor([0.1, 0.1, 0.1], CONFIG) == 0.8
    assert estimate_minutes(DAY, CONFIG, 1.5) == 81


def test_antagonist_isolation_is_paired_before_sets_are_cut() -> None:
    plan = shorten(DAY, 45, CONFIG)
    assert [i.superset_group for i in plan.items] == [None, None, None, None, 1, 1]


def test_a_pair_rests_once_a_round_and_needs_no_transition() -> None:
    curl = replace(isolation(0, "biceps"), superset_group=1)
    pushdown = replace(isolation(1, "triceps"), superset_group=1)
    apart = estimate_seconds((isolation(0, "biceps"), isolation(1, "triceps")), CONFIG)
    # 6 sets and 2 rests of the pair instead of 6 sets, 4 rests and a transition.
    assert apart - estimate_seconds((curl, pushdown), CONFIG) == 4 * 90 - 2 * 120 + 90


def test_barbell_lifts_and_unrelated_muscles_are_not_paired() -> None:
    day = (compound(0, "biceps"), compound(1, "triceps"), isolation(2, "calves"))
    assert all(i.superset_group is None for i in shorten(day, 5, CONFIG).items)
