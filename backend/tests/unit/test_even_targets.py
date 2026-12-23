"""Even targets: docs/progression_plan.md, section 17."""

from datetime import timedelta
from decimal import Decimal

import pytest

from app.engine.config import EngineConfig
from app.engine.plan import remaining_sets
from app.engine.suggest import suggest, with_taken_weight
from app.engine.types import (
    Choice,
    Code,
    Facts,
    Progression,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
    TargetMode,
)
from tests.unit.test_engine import STEP, STRAIGHT, TODAY, work

CONFIG = EngineConfig()


def day(days_ago: int, *reps: int, weight: str = "60") -> Session:
    return Session(TODAY - timedelta(days=days_ago), tuple(work(weight, r) for r in reps))


def weekly(*done: tuple[int, ...]) -> tuple[Session, ...]:
    return tuple(day((len(done) - index) * 4, *reps) for index, reps in enumerate(done))


def run(
    *history: Session,
    target: Target = STRAIGHT,
    step: Decimal = STEP,
    even: bool = True,
    **facts: object,
) -> Suggestion:
    made = Facts(history, target, step, TODAY, even_targets=even, **facts)  # type: ignore[arg-type]
    return suggest(made, CONFIG)


@pytest.mark.parametrize(
    ("done", "reps", "goal"),
    [
        (((12, 9, 7), (11, 9, 8), (12, 10, 8)), (11, 10, 10), 31),
        (((12, 12, 11),), (12, 12, 12), 36),
        (((14, 12, 11),), (12, 12, 12), 36),
        (((11, 11, 11), (11, 10, 8), (10, 10, 9)), (10, 10, 10), 30),  # two weak: down
        (((11, 11, 11), (11, 10, 8)), (12, 11, 11), 34),  # one weak: the goal stands
        (((12, 12, 11), (11, 11, 10), (11, 11, 10), (11, 11, 11)), (12, 11, 11), 34),
        (((12, 10),), (11, 11, 11), 33),  # only a short workout: the missing set filled
        (((11, 11, 10), (12, 12)), (11, 11, 11), 33),  # a short one is left out
        (((12, 10, 8, 7),), (11, 10, 10), 31),  # a set past the plan is not counted
    ],
)
def test_the_goal(done: tuple[tuple[int, ...], ...], reps: tuple[int, ...], goal: int) -> None:
    targets = run(*weekly(*done)).targets

    assert targets is not None and targets.mode == TargetMode.GROW
    assert (targets.reps, targets.goal, targets.open_last) == (reps, goal, True)


def test_a_bad_day_that_was_told_is_not_weak() -> None:
    history = weekly((11, 11, 11), (11, 10, 8), (10, 10, 9))
    targets = run(*history, excused_days=(history[-1].day,)).targets

    assert targets is not None and (targets.goal, targets.lowered) == (34, False)


@pytest.mark.parametrize(
    "history",
    [
        (day(30, 11, 11, 11),),  # the muscles rested for a month
        (day(50, 11, 11, 11),),
    ],
)
def test_nothing_of_late_starts_from_the_bottom(history: tuple[Session, ...]) -> None:
    targets = run(*history).targets

    assert targets is not None
    assert (targets.mode, targets.reps, targets.goal) == (TargetMode.NEW, (8, 8, 8), None)


def test_a_new_weight_starts_from_the_bottom() -> None:
    made = run(day(3, 12, 12, 12))

    assert made.weight == Decimal("62.5") and made.targets is not None
    assert (made.targets.mode, made.targets.reps) == (TargetMode.NEW, (8, 8, 8))


def test_pain_keeps_the_level_and_closes_the_last_set() -> None:
    history = weekly((12, 9, 7), (11, 9, 8), (12, 10, 8))
    targets = run(*history, readiness_low=True).targets

    assert targets is not None
    assert (targets.mode, targets.reps, targets.open_last) == (
        TargetMode.CAREFUL,
        (10, 10, 10),
        False,
    )


@pytest.mark.parametrize(
    "target",
    [
        Target(Scheme.PYRAMID, 3, 8, 12),
        Target(Scheme.STRAIGHT, 3, 8, 12, Progression.EVERY),
    ],
)
def test_no_targets_for_other_schemes(target: Target) -> None:
    assert run(day(3, 12, 10, 8), target=target).targets is None


def test_switched_off_nothing_changes() -> None:
    history = weekly((12, 9, 7), (11, 9, 8))
    off = run(*history, even=False)

    assert off.targets is None
    assert off == run(*history, even=False)
    assert [row.reps for row in remaining_sets(off, history[-1], (), None)] == [12, 12, 12]


def test_a_heavy_step_grows_past_the_range() -> None:
    made = run(day(3, 13, 12, 12, weight="5"))

    assert made.targets is not None
    assert (made.targets.ceiling, made.targets.reps) == (15, (13, 13, 12))


def test_stuck_for_long_offers_the_next_step_and_never_takes_it() -> None:
    history = weekly(
        (12, 11, 10), (12, 11, 11), (11, 11, 10), (12, 11, 10), (11, 11, 11), (12, 10, 11)
    )
    made = run(*history)

    assert made.weight == Decimal(60) and made.targets is not None
    assert made.targets.stale == 4
    assert [(o.choice, o.weight) for o in made.options] == [(Choice.STUCK, Decimal("62.5"))]
    assert run(*history[:-1]).options == ()

    taken = with_taken_weight(made, (work("62.5", 9),))
    assert taken.weight == Decimal("62.5") and taken.targets is not None
    assert taken.targets.mode == TargetMode.NEW

    # The weight taken with the button gets the two workouts of any new weight.
    tried = day(1, 9, 8, 7, weight="62.5")
    assert run(*history, tried).main == Code.NEW_WEIGHT_AGAIN


@pytest.mark.parametrize(
    ("done", "left"),
    [
        ((), [11, 10, 10]),
        ((11,), [10, 10]),
        ((9,), [9, 9]),
        ((12,), [10, 10]),  # more than asked does not raise the next ones
    ],
)
def test_the_sets_still_to_do(done: tuple[int, ...], left: list[int]) -> None:
    history = weekly((12, 9, 7), (11, 9, 8), (12, 10, 8))
    made = run(*history)
    sets: tuple[SetFact, ...] = tuple(work("60", r) for r in done)

    rows = remaining_sets(made, history[-1], sets, None)

    assert [row.reps for row in rows] == left
    assert [row.open_to for row in rows] == [None] * (len(left) - 1) + [12]
