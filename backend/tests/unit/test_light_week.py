"""A light week: what it takes off, and that nothing is remembered as weakness after it."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.domain.entities.preferences import Experience, LightWeekState
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.light_week import is_light, light_sets, worth_offering
from app.engine.config import EngineConfig
from app.engine.suggest import ease_during_light_week, suggest
from app.engine.types import (
    BreakReason,
    Code,
    Facts,
    Kind,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
    WeightType,
)

CONFIG = EngineConfig()
MONDAY = date(2026, 12, 21)
PLAN = Target(Scheme.STRAIGHT, 3, 8, 12)


def session(day: date, weight: str, *reps: int) -> Session:
    return Session(day, tuple(SetFact(Kind.WORK, Decimal(weight), r) for r in reps))


def ask(
    history: list[Session],
    today: date,
    step: str = "2.5",
    *,
    light: bool = True,
    light_days: tuple[date, ...] = (),
    weight_type: WeightType = WeightType.TOTAL,
    floor: str | None = None,
    pain: bool = False,
    reason: BreakReason = BreakReason.REST,
) -> Suggestion:
    days = {s.day for s in history} | set(light_days)
    return suggest(
        Facts(
            tuple(history),
            PLAN,
            Decimal(step),
            today,
            muscle_days=tuple(sorted(days)),
            light_week=light,
            light_days=light_days,
            weight_type=weight_type,
            light_floor=None if floor is None else Decimal(floor),
            pain=pain,
            break_reason=reason,
        ),
        CONFIG,
    )


@pytest.mark.parametrize(
    ("usual", "step", "light"),
    [
        ("60", "2.5", "55"),
        ("100", "2.5", "90"),
        ("7.5", "1.25", "6.25"),  # rounding would keep the weight: a step down
        ("7.5", "2.5", "5"),
        ("10", "2.5", "7.5"),
        ("5", "5", "5"),  # the smallest there is
    ],
)
def test_the_weight_is_a_tenth_less_and_a_step_at_least(usual: str, step: str, light: str) -> None:
    made = ask([session(MONDAY - timedelta(days=3), usual, 10, 9, 9)], MONDAY, step)
    assert made.weight == Decimal(light)
    assert (made.main, made.reps_low, made.reps_high) == (Code.LIGHT_WEEK, 8, 12)
    assert made.reasons[-1].params["usual"] == usual


def test_it_starts_from_the_weight_before_the_earned_step() -> None:
    made = ask([session(MONDAY - timedelta(days=3), "60", 12, 12, 12)], MONDAY)
    assert made.weight == Decimal("55")
    assert not made.options and made.targets is None and made.would_be is None


def test_never_under_the_empty_bar() -> None:
    made = ask([session(MONDAY - timedelta(days=3), "20", 10, 10, 10)], MONDAY, floor="20")
    assert made.weight == Decimal("20")


def test_more_help_and_less_on_the_belt() -> None:
    before = MONDAY - timedelta(days=3)
    helped = ask([session(before, "-20", 10, 10, 10)], MONDAY, "5", weight_type=WeightType.ASSISTED)
    assert helped.weight == Decimal("-25")
    body = ask([session(before, "0", 10, 10, 10)], MONDAY, weight_type=WeightType.ADDED)
    assert body.weight == Decimal("0")


def test_reductions_do_not_add_up() -> None:
    long_ago = session(MONDAY - timedelta(days=45), "60", 10, 10, 10)
    alone = ask([long_ago], MONDAY, light=False)
    both = ask([long_ago], MONDAY)
    assert alone.weight is not None and both.weight == min(alone.weight, Decimal("55"))


def test_after_it_the_earned_weight_is_still_there() -> None:
    before = MONDAY - timedelta(days=4)
    light = (MONDAY, MONDAY + timedelta(days=3))
    after = MONDAY + timedelta(days=11)  # fifteen days since the last full workout
    made = ask([session(before, "60", 12, 12, 12)], after, light=False, light_days=light)
    assert made.weight == Decimal("62.5")
    held = ask([session(before, "60", 10, 9, 9)], after, light=False, light_days=light)
    assert held.weight == Decimal("60")


def test_only_easier_advice_during_it() -> None:
    limit = SetFact(Kind.FAILURE, Decimal(55), 12, 0)
    said = ease_during_light_week(limit, None)
    assert said is not None and said.code == Code.KEEP_RESERVE
    assert ease_during_light_week(SetFact(Kind.WORK, Decimal(55), 12, 4), None) is None


def test_a_set_less_but_two_stay_two() -> None:
    assert [light_sets(n, CONFIG) for n in (1, 2, 3, 4, 5)] == [1, 2, 2, 3, 4]


def test_it_lasts_until_sunday() -> None:
    state = LightWeekState(week=MONDAY)
    assert is_light(state, MONDAY + timedelta(days=6))
    assert not is_light(state, MONDAY + timedelta(days=7))
    assert not is_light(state, MONDAY - timedelta(days=1))
    assert not is_light(LightWeekState(), MONDAY)


def workout(day: date, light: bool = False) -> WorkoutEntity:
    found = MagicMock(spec=WorkoutEntity)
    found.performed_on, found.light_week = day, light
    found.exercises = (MagicMock(sets=(1,)),)
    found.finished_at = datetime(day.year, day.month, day.day, tzinfo=UTC)
    return found


def weeks(count: int, light: int | None = None) -> list[WorkoutEntity]:
    """Two workouts a week over the full weeks before MONDAY; `light` weeks ago was a light one."""
    return [
        workout(MONDAY - timedelta(weeks=n) + timedelta(days=d), light == n)
        for n in range(count, 0, -1)
        for d in (0, 3)
    ]


def test_offered_after_six_full_weeks() -> None:
    skilled = Experience.ONE_TO_THREE
    nothing = LightWeekState()
    assert worth_offering(weeks(6), nothing, skilled, MONDAY, CONFIG)
    assert not worth_offering(weeks(5), nothing, skilled, MONDAY, CONFIG)
    assert not worth_offering(weeks(8, light=4), nothing, skilled, MONDAY, CONFIG)
    missed = [w for w in weeks(8) if w.performed_on != MONDAY - timedelta(weeks=3)]
    assert not worth_offering(missed, nothing, skilled, MONDAY, CONFIG)


def test_not_offered_to_a_newcomer_nor_again_too_soon() -> None:
    nothing = LightWeekState()
    assert not worth_offering(weeks(8), nothing, Experience.BEGINNER, MONDAY, CONFIG)
    assert worth_offering(weeks(14), nothing, Experience.BEGINNER, MONDAY, CONFIG)
    said_no = LightWeekState(declined_on=MONDAY - timedelta(days=13))
    assert not worth_offering(weeks(14), said_no, None, MONDAY, CONFIG)
    assert worth_offering(weeks(14), said_no, None, MONDAY + timedelta(days=1), CONFIG)
    chosen = LightWeekState(week=MONDAY + timedelta(weeks=1))
    assert not worth_offering(weeks(14), chosen, None, MONDAY, CONFIG)
