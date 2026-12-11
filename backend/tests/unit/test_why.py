import random
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.engine.config import EngineConfig
from app.engine.progress import Status, judge_progress
from app.engine.types import Kind, Session, SetFact
from app.engine.why import Explanation, SetRole, explain

CONFIG = EngineConfig()
TODAY = date(2026, 6, 1)
STEP = Decimal("2.5")


def pairs(*done: tuple[str, int]) -> tuple[SetFact, ...]:
    return tuple(SetFact(Kind.WORK, Decimal(w), r) for w, r in done)


def weekly(*workouts: tuple[SetFact, ...]) -> tuple[Session, ...]:
    return tuple(
        Session(TODAY - timedelta(weeks=len(workouts) - i), sets) for i, sets in enumerate(workouts)
    )


def flips(history: tuple[Session, ...], weight: Decimal, reps: int) -> None:
    """The promise holds for the set alone, after lead-ins and after the usual workout."""
    done = SetFact(Kind.WORK, weight, reps)
    lead_in = SetFact(Kind.WORK, weight / 2, 12)
    for sets in ((done,), (lead_in, done), (*history[-1].sets, done)):
        next_one = Session(TODAY, sets)
        assert judge_progress((*history, next_one), CONFIG).status == Status.GROWING, sets


def goals(explanation: Explanation) -> list[tuple[str, int]]:
    return [(f"{g.weight}", g.reps) for g in explanation.goals]


# The rope pushdown: the same top weight, a heavier set short of the range.
ROPE = weekly(*[pairs(("20", 10), ("20", 10))] * 4, pairs(("20", 10), ("25", 5)))
# The bench: weights change from set to set.
BENCH = weekly(
    pairs(("40", 12), ("50", 10), ("60", 8)),
    pairs(("40", 12), ("50", 10), ("60", 8)),
    pairs(("40", 12), ("60", 8), ("60", 6)),
    pairs(("40", 12), ("50", 10), ("60", 7)),
    pairs(("40", 12), ("50", 10), ("60", 8)),
)


@pytest.mark.parametrize("history", [ROPE, BENCH])
def test_a_plateau_promises_what_really_flips_it(history: tuple[Session, ...]) -> None:
    explanation = explain(history, STEP, TODAY, CONFIG)

    assert explanation.progress.status == Status.PLATEAU
    assert not explanation.already
    assert len(explanation.goals) == 2
    for goal in explanation.goals:
        flips(history, goal.weight, goal.reps)
    more_reps, more_weight = explanation.goals
    assert more_weight.weight > more_reps.weight


def test_the_goal_is_the_smallest_one() -> None:
    explanation = explain(ROPE, STEP, TODAY, CONFIG)
    first = explanation.goals[0]

    less = Session(TODAY, (SetFact(Kind.WORK, first.weight, first.reps - 1),))
    assert judge_progress((*ROPE, less), CONFIG).status != Status.GROWING


def test_the_sets_are_marked_by_their_part_in_the_verdict() -> None:
    warmup = SetFact(Kind.WARMUP, Decimal(20), 10)
    history = weekly(
        *[pairs(("60", 8))] * 3,
        pairs(("60", 7)),
        (warmup, *pairs(("20", 12), ("60", 8), ("60", 5))),
    )

    explanation = explain(history, STEP, TODAY, CONFIG)

    assert [w.latest for w in explanation.compared] == [False, False, False, True, True]
    assert [s.role for s in explanation.compared[-1].sets] == [
        SetRole.WARMUP,
        SetRole.LIGHT,
        SetRole.DECIDING,
        SetRole.SHORT,
    ]
    for estimate in (explanation.estimate_before, explanation.estimate_after):
        assert estimate is not None and round(estimate, 2) == Decimal(76)


def test_one_workout_already_says_what_to_beat() -> None:
    history = weekly(pairs(("40", 10)))

    explanation = explain(history, STEP, TODAY, CONFIG)

    assert explanation.progress.status == Status.LOW_DATA
    assert goals(explanation) == [("40", 11), ("42.5", 8)]


def test_nothing_to_compare_promises_nothing() -> None:
    explanation = explain((), STEP, TODAY, CONFIG)

    assert explanation.goals == () and explanation.compared == ()


def test_growth_the_next_workout_cannot_take_away() -> None:
    history = weekly(*[pairs(("40", 10))] * 4, pairs(("40", 12)))

    explanation = explain(history, STEP, TODAY, CONFIG)

    assert explanation.progress.status == Status.GROWING
    assert explanation.already
    worst = Session(TODAY, pairs(("20", 1)))
    assert judge_progress((*history, worst), CONFIG).status == Status.GROWING


def test_help_of_a_machine_grows_by_getting_smaller() -> None:
    history = weekly(*[pairs(("-20", 10))] * 5)

    explanation = explain(history, STEP, TODAY, CONFIG)

    for goal in explanation.goals:
        flips(history, goal.weight, goal.reps)
    assert explanation.goals[-1].weight > Decimal(-20)


@pytest.mark.parametrize("seed", range(300))
def test_every_promise_is_true(seed: int) -> None:
    random.seed(seed)
    base = Decimal(random.choice(["0", "7.5", "20", "42.5", "100", "-25"]))

    def one() -> tuple[SetFact, ...]:
        return tuple(
            SetFact(Kind.WORK, base + STEP * random.randint(0, 4), random.randint(1, 16))
            for _ in range(random.randint(1, 5))
        )

    history = weekly(*[one() for _ in range(random.randint(1, 6))])

    for goal in explain(history, STEP, TODAY, CONFIG).goals:
        flips(history, goal.weight, goal.reps)


def test_an_old_best_leaving_the_comparison_is_said_instead_of_a_goal() -> None:
    history = weekly(pairs(("50", 10)), *[pairs(("50", 8))] * 3, pairs(("50", 9)))

    explanation = explain(history, STEP, TODAY, CONFIG)

    assert explanation.progress.status == Status.PLATEAU
    assert explanation.already and explanation.goals == ()
    assert judge_progress((*history, Session(TODAY, pairs(("20", 1)))), CONFIG).status == (
        Status.GROWING
    )


def test_the_heavier_goal_is_heavier_than_the_other_one() -> None:
    history = weekly(*[pairs(("80", 10))] * 4, pairs(("70", 10)))

    first, second = explain(history, STEP, TODAY, CONFIG).goals

    assert second.weight > first.weight
