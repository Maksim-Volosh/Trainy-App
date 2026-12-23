"""Even targets during and after an exercise: docs/progression_plan.md, section 17."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from app.engine.plan import remaining_sets
from app.engine.suggest import adjust_during_workout, suggest
from app.engine.targets import during, verdict
from app.engine.types import (
    Code,
    ExerciseVerdict,
    Facts,
    SetFact,
    Suggestion,
    VerdictCode,
)
from tests.unit.test_engine import STEP, STRAIGHT, TODAY, work
from tests.unit.test_even_targets import CONFIG, day, run, weekly

WEIGHT = Decimal("60")


def note(done: SetFact, index: int = 0, *, known: bool = True) -> Code | None:
    """What is said after a set, the goals being 11, 10, 10."""
    targets = run(day(4, 12, 10, 8)).targets
    assert targets is not None
    adjustment = adjust_during_workout(done, STRAIGHT, STEP, CONFIG, last_set=index == 2)
    said = during(adjustment, done, index, targets, WEIGHT, known, CONFIG)
    return None if said is None else said.code


@pytest.mark.parametrize(
    ("done", "index", "known", "code"),
    [
        (work("60", 12, 4), 0, True, Code.EASY_LATER),
        (work("60", 10, 4), 0, True, Code.EASY_LATER),
        (work("60", 12, 4), 0, False, Code.OFFER_MORE),  # a new exercise: find the weight
        (work("60", 18, 4), 0, True, Code.OFFER_MORE),  # far over the ceiling: plainly light
        (work("60", 12, 4), 2, True, None),
        (work("60", 12), 0, True, Code.AHEAD),
        (work("60", 13), 0, True, Code.ABOVE_CEILING),
        (work("60", 7), 0, True, Code.TOO_HEAVY),
        (work("60", 11), 0, True, None),
    ],
)
def test_what_is_said_after_a_set(
    done: SetFact, index: int, known: bool, code: Code | None
) -> None:
    assert note(done, index, known=known) == code


@pytest.mark.parametrize(
    ("done", "left"),
    [
        ((), [11, 10, 10]),
        ((11,), [10, 10]),
        ((9,), [9, 9]),  # a harder day: evened out to what was done
        ((12,), [10, 10]),  # more than asked is not carried forward
        ((11, 9), [9]),
    ],
)
def test_the_sets_left(done: tuple[int, ...], left: list[int]) -> None:
    made = run(day(4, 12, 10, 8))
    rows = remaining_sets(made, None, tuple(work("60", r) for r in done), None)

    assert [row.reps for row in rows] == left
    assert rows[-1].open_to == 12


def ended(
    history: tuple[object, ...],
    *reps: int,
    reserve: int | None = None,
    pain: bool = False,
    step: Decimal = STEP,
) -> ExerciseVerdict | None:
    """The verdict of today's sets after this history, as the application asks for it."""
    before = Facts(history, STRAIGHT, step, TODAY, even_targets=True, pain=pain)  # type: ignore[arg-type]
    made: Suggestion = suggest(before, CONFIG)
    assert made.targets is not None and made.weight is not None
    today = tuple(SetFact(work("60", 1).kind, made.weight, r, reserve) for r in reps)
    after = replace(
        before,
        history=(*before.history, replace(day(0, *reps), sets=today)),
        today=TODAY + timedelta(days=3),
    )
    return verdict(
        today,
        made.targets,
        made.weight,
        8,
        12,
        suggest(after, CONFIG),
        CONFIG,
        new_weight=False,
        first_time_with_it=False,
        pain=pain,
    )


BEFORE = weekly((12, 10, 9))  # best 31, goal 32: 11, 11, 10


@pytest.mark.parametrize(
    ("reps", "reserve", "code"),
    [
        ((12, 12, 12), None, VerdictCode.RAISE),
        ((11, 10, 12), 3, VerdictCode.RAISE_EASY),
        ((12, 12, 12), 0, VerdictCode.RAISE_LIMIT),
        ((11, 11, 11), None, VerdictCode.GOAL_MET),
        ((11, 10, 10), None, VerdictCode.SAME),
        ((11, 10, 9), None, VerdictCode.SAME),  # one fewer is no bad day
        ((10, 10, 9), None, VerdictCode.BELOW),
        ((8, 7, 7), None, VerdictCode.MISSED),
    ],
)
def test_the_verdict(reps: tuple[int, ...], reserve: int | None, code: VerdictCode) -> None:
    said = ended(BEFORE, *reps, reserve=reserve)

    assert said is not None and said.code == code


def test_the_verdict_tells_what_comes_next() -> None:
    said = ended(BEFORE, 11, 11, 11)

    assert said is not None
    assert said.params == {
        "high": "12",
        "targets": "12, 11, 11",
        "total": "33",
        "more": "2",
    }


def test_a_second_weak_workout_brings_the_goal_nearer() -> None:
    said = ended(weekly((11, 11, 11), (10, 10, 9)), 10, 9, 9)

    assert said is not None and said.code == VerdictCode.LOWERED
    assert said.params["targets"] == "10, 10, 10"  # one more than the better of the two


def test_pain_holds_the_weight_of_a_topped_exercise() -> None:
    said = ended(BEFORE, 12, 12, 12, pain=True)

    assert said is not None and said.code == VerdictCode.RAISE_HELD


def test_a_big_step_offers_the_weight_or_more_repetitions() -> None:
    said = ended(BEFORE, 13, 12, 12, step=Decimal("10"))

    assert said is not None and said.code == VerdictCode.RAISE_BIG
    assert "over" not in said.params
    assert (said.params["base"], said.params["high"]) == ("12", "15")


def test_the_same_goal_is_promised_only_when_it_stays() -> None:
    kept = ended(BEFORE, 10, 10, 9)
    # The best (11, 11, 11) leaves the three latest workouts: the next goal is lower.
    fallen = ended(weekly((11, 11, 11), (11, 11, 9), (11, 10, 9)), 10, 10, 9)
    short = ended(weekly((11, 11, 11), (11, 11, 9), (11, 10, 9)), 11, 11, 7)

    assert kept is not None and kept.code == VerdictCode.BELOW and "moved" not in kept.params
    assert fallen is not None and fallen.code == VerdictCode.BELOW
    assert fallen.params["moved"] and fallen.params["targets"] == "11, 11, 10"
    assert short is not None and short.code == VerdictCode.MISSED and short.params["moved"]


def test_with_pain_the_level_is_kept_not_called_the_best() -> None:
    said = ended(weekly((8, 8, 8)), 8, 8, 8, pain=True)
    usual = ended(weekly((8, 8, 8)), 8, 8, 8)

    assert said is not None and said.code == VerdictCode.SAME and said.params["held"]
    assert usual is not None and "held" not in usual.params


def test_the_level_held_a_repetition_short_is_told_so() -> None:
    said = ended(BEFORE, 11, 10, 9)

    assert said is not None and (said.params["total"], said.params["less"]) == ("30", "1")


@pytest.mark.parametrize(
    ("reps", "code"),
    [
        ((11, 11), VerdictCode.GOAL_MET),
        ((11, 10), VerdictCode.SAME),
        ((9, 9), VerdictCode.BELOW),
        ((9, 7), VerdictCode.MISSED),
    ],
)
def test_who_keeps_doing_fewer_sets_is_judged_by_them(
    reps: tuple[int, ...], code: VerdictCode
) -> None:
    said = ended(weekly((10, 9), (11, 10), (10, 10)), *reps)

    assert said is not None and said.code == code


def test_a_ladder_is_not_fewer_sets() -> None:
    ladder = replace(day(4), sets=(work("50", 12), work("60", 10), work("65", 6)))

    assert ended((ladder, ladder), 10) is None


def test_all_the_sets_after_fewer_are_judged_by_the_goal() -> None:
    # 11 and 10 with the third set taken as the last one: best 31.
    said = ended(weekly((11, 10)), 11, 11, 9)

    assert said is not None and said.code == VerdictCode.SAME
    assert "done" not in said.params


def test_too_few_sets_get_no_verdict() -> None:
    assert ended(BEFORE, 11, 11) is None


def test_a_last_set_over_the_ceiling_is_told() -> None:
    said = ended(BEFORE, 10, 10, 13)

    assert said is not None and said.params["over"] == "13"
