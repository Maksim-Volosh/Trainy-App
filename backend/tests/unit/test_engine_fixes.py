"""One test per bug of the audit of the experimental branch, with its own input."""

from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pytest

from app.engine.config import EngineConfig
from app.engine.plan import remaining_sets, warmup_sets
from app.engine.progress import Status, judge_progress
from app.engine.records import RecordColor, RecordKind, find_records
from app.engine.suggest import adjust_during_workout, suggest
from app.engine.types import (
    BreakReason,
    Choice,
    Code,
    Facts,
    Flag,
    Kind,
    Progression,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
    WeightType,
)

CONFIG = EngineConfig()
STEP = Decimal("2.5")
TODAY = date(2026, 3, 31)
STRAIGHT = Target(Scheme.STRAIGHT, 3, 8, 12)
EVERY = Target(Scheme.STRAIGHT, 3, 8, 12, Progression.EVERY)


def work(weight: str, reps: int, reserve: int | None = None, kind: Kind = Kind.WORK) -> SetFact:
    return SetFact(kind, Decimal(weight), reps, reserve)


def hard(weight: str, reps: int) -> SetFact:
    return work(weight, reps, 0, Kind.FAILURE)


def sets(weight: str, *reps: int) -> tuple[SetFact, ...]:
    return tuple(work(weight, r) for r in reps)


def timeline(*entries: tuple[int, tuple[SetFact, ...]]) -> tuple[Session, ...]:
    """Entries are (days before today, sets), oldest first."""
    return tuple(Session(TODAY - timedelta(days=ago), done) for ago, done in entries)


def weekly(*done: tuple[SetFact, ...], last: int = 7, every: int = 7) -> tuple[Session, ...]:
    count = len(done)
    return timeline(*((last + every * (count - 1 - i), s) for i, s in enumerate(done)))


def run(
    history: Sequence[Session],
    target: Target = STRAIGHT,
    step: str = "2.5",
    reason: BreakReason = BreakReason.REST,
    **extra: Any,
) -> Suggestion:
    facts = Facts(tuple(history), target, Decimal(step), TODAY, reason, **extra)
    return suggest(facts, CONFIG)


def codes(suggestion: Suggestion) -> list[Code]:
    return [r.code for r in suggestion.reasons]


# A1


@pytest.mark.parametrize(
    "last",
    [
        (work("60", 12), work("60", 12), hard("60", 12)),
        (work("60", 13), work("60", 13), hard("60", 13)),
    ],
)
def test_a1_failure_on_last_set_does_not_freeze(last: tuple[SetFact, ...]) -> None:
    suggestion = run(weekly(last))

    assert suggestion.weight == Decimal("62.5")
    assert suggestion.main == Code.TOP_REACHED


def test_a1_the_limit_holds_a_weight_only_once() -> None:
    limit = tuple(work("60", 12, 0) for _ in range(3))

    first = run(weekly(limit))
    assert (first.weight, first.main) == (Decimal(60), Code.LIMIT_REACHED)
    assert first.limit == Code.LIMIT_REACHED
    assert first.would_be == Decimal("62.5")

    again = run(weekly(limit, limit))
    assert again.weight == Decimal("62.5")


# A2, A3


def test_a2_a_ten_day_rhythm_still_adds_weight() -> None:
    top = sets("60", 12, 12, 12)
    suggestion = run(weekly(top, top, top, top, last=10, every=10))

    assert suggestion.weight in (Decimal("62.5"), Decimal(65))
    assert Flag.AFTER_BREAK not in suggestion.flags


def test_a3_a_weekly_rhythm_is_not_a_return_from_a_break() -> None:
    suggestion = run(
        weekly(
            sets("60", 12, 12, 11),
            sets("62.5", 7, 7, 6),
            sets("62.5", 7, 6, 6),
            sets("60", 9, 9, 8),
        )
    )

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.ADD_REPS)
    assert Code.RETURNING not in codes(suggestion)


# A4


def test_a4_a_weight_missed_twice_is_not_familiar() -> None:
    missed = sets("12.5", 8, 7, 6)
    top = sets("10", 12, 12, 12)
    suggestion = run(weekly(top, missed, missed, top, last=3, every=4))

    assert (suggestion.weight, suggestion.main) == (Decimal("10"), Code.MORE_REPS)
    assert suggestion.reps_high == 15
    assert [(o.choice, o.weight) for o in suggestion.options] == [(Choice.WEIGHT, Decimal("12.5"))]


# A5, A15


def test_a5_growing_reps_above_the_estimate_limit_are_growth() -> None:
    history = weekly(*(sets("8", r, r, r) for r in (12, 13, 14, 15, 15)))

    assert judge_progress(history, CONFIG).status == Status.GROWING


def test_a15_going_up_and_back_is_a_plateau() -> None:
    history = weekly(
        sets("60", 12, 12, 12),
        sets("62.5", 10, 9, 8),
        sets("62.5", 10, 9, 8),
        sets("60", 12, 11, 11),
        sets("60", 12, 12, 11),
    )

    assert judge_progress(history, CONFIG).status == Status.PLATEAU


def test_a15_a_growing_weight_is_still_growth() -> None:
    history = weekly(sets("60", 10), sets("62.5", 10), sets("65", 10))

    assert judge_progress(history, CONFIG).status == Status.GROWING


def test_a_full_window_of_ten_days_is_no_plateau_yet() -> None:
    history = weekly(*(sets("60", 10, 10, 10) for _ in range(5)), last=2, every=2)

    assert judge_progress(history, CONFIG).status == Status.HOLDING


# A6


def test_a6_extra_weight_never_goes_below_zero() -> None:
    missed = sets("0", 5, 4, 4)
    suggestion = run(weekly(missed, missed), weight_type=WeightType.ADDED)

    assert (suggestion.weight, suggestion.main) == (Decimal(0), Code.AT_FLOOR)
    assert suggestion.would_be is None


def test_a6_a_missed_set_without_extra_weight_is_not_too_heavy() -> None:
    advice = adjust_during_workout(
        work("0", 5), STRAIGHT, STEP, CONFIG, weight_type=WeightType.ADDED
    )

    assert advice is not None
    assert (advice.code, advice.weight) == (Code.AT_FLOOR, Decimal(0))


def test_a6_assistance_never_turns_into_extra_weight() -> None:
    top = sets("0", 12, 12, 12)
    suggestion = run(weekly(top), weight_type=WeightType.ASSISTED)

    assert suggestion.weight == 0


def test_a6_a_bar_never_goes_below_one_step() -> None:
    missed = sets("2.5", 5, 4, 4)

    assert run(weekly(missed, missed)).weight == Decimal("2.5")


# A7


@pytest.mark.parametrize(("done", "expected"), [(11, None), (9, "57.5")])
def test_a7_failure_within_the_range_reduces_only_near_the_bottom(
    done: int, expected: str | None
) -> None:
    advice = adjust_during_workout(hard("60", done), STRAIGHT, STEP, CONFIG)

    if expected is None:
        assert advice is None
    else:
        assert advice is not None
        assert (advice.code, advice.weight) == (Code.TOO_HEAVY, Decimal(expected))


# A8, A9, A10, A11


def test_a8_the_way_back_does_not_ask_for_extra_reps() -> None:
    history = timeline(
        (55, sets("25", 12, 12, 12)),
        (48, sets("25", 10, 10, 9)),
        (3, sets("22.5", 10, 10, 11)),
    )
    suggestion = run(history)

    assert (suggestion.weight, suggestion.main) == (Decimal(25), Code.RETURNING)
    assert (suggestion.reps_low, suggestion.reps_high) == (8, 12)
    assert suggestion.options == ()


def test_a9_the_weight_from_before_the_break_comes_back() -> None:
    history = list(timeline((70, sets("100", 10, 10, 10))))
    first = run([Session(TODAY - timedelta(days=40), history[0].sets)], reason=BreakReason.SICK)
    assert (first.weight, first.main) == (Decimal(90), Code.BREAK_REDUCE)
    assert first.reasons[-1].params["n"] == "3"
    assert first.reasons[-1].params["before"] == "100"

    history = [Session(TODAY - timedelta(days=70), history[0].sets)]
    history.append(Session(TODAY - timedelta(days=30), sets("90", 9, 9, 8)))
    got = []
    for index in range(3):
        day = TODAY - timedelta(days=30) + timedelta(days=7 * (index + 1))
        facts = Facts(tuple(history), STRAIGHT, STEP, day)
        weight = suggest(facts, CONFIG).weight
        assert weight is not None
        got.append(weight)
        history.append(Session(day, sets(str(weight), 9, 9, 8)))

    assert got == [Decimal(95), Decimal("97.5"), Decimal(100)]


@pytest.mark.parametrize(
    ("weight", "step", "pause", "reason", "expected", "reduced"),
    [
        ("40", "5", 30, BreakReason.REST, "40", False),
        ("40", "5", 100, BreakReason.SICK, "35", True),
        ("10", "2.5", 100, BreakReason.SICK, "10", False),
    ],
)
def test_a10_a_reduction_is_rounded_towards_the_smaller_one(
    weight: str, step: str, pause: int, reason: BreakReason, expected: str, reduced: bool
) -> None:
    suggestion = run(timeline((pause, sets(weight, 10, 10, 10))), step=step, reason=reason)

    assert suggestion.weight == Decimal(expected)
    assert (Flag.AFTER_BREAK in suggestion.flags) == reduced
    assert (Code.BREAK_REDUCE in codes(suggestion)) == reduced


def test_a11_half_a_year_off_takes_a_quarter() -> None:
    suggestion = run(timeline((200, sets("100", 10, 10, 10))))

    assert suggestion.weight == Decimal(75)


# A12


def test_a12_pain_holds_the_weight_after_a_short_pause() -> None:
    suggestion = run(timeline((2, sets("80", 12, 12, 12))), pain=True)

    assert (suggestion.weight, suggestion.main) == (Decimal(80), Code.PAIN_HOLD)
    assert suggestion.limit == Code.PAIN_HOLD
    assert suggestion.options == ()


# A13


def test_a13_a_pyramid_has_no_warmups_besides_its_lead_ins() -> None:
    target = Target(Scheme.PYRAMID, 4, 6, 10)
    history = weekly((work("40", 12), work("50", 12), work("60", 10), work("65", 7)))
    suggestion = run(history, target=target)
    planned = (
        *warmup_sets(suggestion.weight, STEP, (), CONFIG, scheme=Scheme.PYRAMID),
        *remaining_sets(suggestion, history[-1], (), None),
    )

    assert planned
    assert all(p.kind != Kind.WARMUP for p in planned)


# A14


def test_a14_one_cup_of_a_kind_per_workout() -> None:
    history = weekly(sets("80", 8, 8, 8), sets("82.5", 8, 8, 8))

    marks = find_records(history, lambda _: False, CONFIG)[1]

    cups = [kind for m in marks if m and m.color == RecordColor.GOLD for kind in m.kinds]
    assert sorted(cups) == [RecordKind.ESTIMATE, RecordKind.WEIGHT]
    assert marks[0] is not None and marks[1] is None and marks[2] is None


# A16


def test_a16_light_imported_sets_are_warmups() -> None:
    history = tuple(
        Session(s.day, s.sets, imported=True)
        for s in weekly(
            (work("20", 12), work("60", 10), work("60", 10)),
            (work("20", 15), work("60", 10), work("60", 10)),
        )
    )

    marks = find_records(history, lambda _: False, CONFIG)

    assert marks[1] == [None, None, None]


# A17


def test_a17_every_workout_grows_reps_before_a_big_step() -> None:
    low = run(weekly(sets("20", 8, 8, 8)), target=EVERY)
    assert (low.weight, low.main, low.reps_high) == (Decimal(20), Code.MORE_REPS, 12)

    high = run(weekly(sets("20", 12, 12, 12)), target=EVERY)
    assert high.weight == Decimal("22.5")


# The contract


def test_the_main_code_and_the_weight_without_the_limit() -> None:
    suggestion = run(timeline((30, sets("90", 12, 12, 12))))

    assert suggestion.main == suggestion.limit == Code.BREAK_REDUCE
    assert suggestion.would_be is not None and suggestion.would_be > Decimal(90)


def test_a_suggestion_nothing_limits() -> None:
    suggestion = run(weekly(sets("60", 10, 10, 10)))

    assert (suggestion.main, suggestion.limit, suggestion.would_be) == (Code.ADD_REPS, None, None)


# The plateau of the lighter break


def test_twenty_days_of_rest_change_nothing() -> None:
    suggestion = run(timeline((20, sets("60", 12, 12, 12))))

    assert suggestion.main == Code.TOP_STEADY
    assert Flag.AFTER_BREAK not in suggestion.flags


# In-workout drop (4.5)


@pytest.mark.parametrize(
    ("second", "rest", "expected"),
    [(7, 90, "rest_more"), (6, 180, "enough_for_today"), (8, 90, None)],
)
def test_a_sharp_drop_of_reps(second: int, rest: int, expected: str | None) -> None:
    advice = adjust_during_workout(
        work("80", second), STRAIGHT, STEP, CONFIG, first=work("80", 10), rested=rest
    )

    assert (advice and advice.code) == expected


# R1-R6 of the second analysis of the advice (2026-12-11)


def pairs(*done: tuple[str, int]) -> tuple[SetFact, ...]:
    return tuple(work(weight, reps) for weight, reps in done)


def test_r1_growth_on_the_rope_is_seen_across_mixed_weights() -> None:
    history = weekly(
        pairs(("17.5", 14), ("20", 10)),
        pairs(("20", 14), ("25", 10), ("25", 8)),
        pairs(("20", 10), ("22.5", 10), ("20", 8)),
        pairs(("20", 10), ("22.5", 12), ("25", 8)),
        pairs(("20", 10), ("22.5", 10), ("22.5", 11)),
    )

    assert judge_progress(history, CONFIG).status == Status.GROWING


def test_r1_a_back_off_set_short_of_the_range_is_no_growth() -> None:
    plain, extra = sets("120", 10), pairs(("120", 10), ("120", 6))

    assert (
        judge_progress(weekly(plain, plain, plain, extra, plain), CONFIG).status == Status.PLATEAU
    )


def test_r2_the_working_weight_is_the_heaviest_one_within_the_range() -> None:
    suggestion = run(weekly(pairs(("10", 10), ("10", 12), ("15", 10))))

    assert suggestion.weight == Decimal(15)


def test_r2_the_bottom_of_the_range_is_the_one_of_the_target() -> None:
    target = Target(Scheme.STRAIGHT, 3, 5, 8)
    suggestion = run(weekly(pairs(("100", 6), ("100", 6), ("60", 8))), target)

    assert suggestion.weight == Decimal(100)


def test_r4_a_light_day_does_not_move_the_weight() -> None:
    history = weekly(sets("60", 10, 10, 10), sets("60", 11, 11, 11), sets("42.5", 12, 12, 12))
    suggestion = run(history)

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.ADD_REPS)


@pytest.mark.parametrize("extra", [{"pain": True}, {"reason": BreakReason.SICK}])
def test_r4_a_light_day_for_pain_or_illness_stays(extra: dict[str, Any]) -> None:
    history = weekly(sets("60", 10, 10, 10), sets("42.5", 10, 10, 10))

    weight = run(history, **extra).weight

    assert weight is not None and weight <= Decimal("42.5")


def test_r4_two_light_workouts_are_a_real_step_down() -> None:
    light = sets("42.5", 10, 10, 10)

    assert run(weekly(sets("60", 11, 11, 11), light, light)).weight == Decimal("42.5")


def test_one_top_set_is_not_enough_to_add_weight() -> None:
    suggestion = run(weekly(sets("60", 12)))

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.ADD_REPS)


def test_the_one_heavy_set_of_a_pyramid_at_the_top_still_adds_weight() -> None:
    target = Target(Scheme.PYRAMID, 3, 6, 10)
    suggestion = run(weekly(pairs(("40", 12), ("50", 10), ("60", 10))), target)

    assert suggestion.weight == Decimal("62.5")


def test_one_set_short_of_the_target_at_the_top_adds_weight() -> None:
    assert run(weekly(sets("60", 12, 12))).weight == Decimal(65)


def shown(history: tuple[Session, ...]) -> tuple[Status, str, str]:
    progress = judge_progress(history, CONFIG)
    assert progress.before is not None and progress.after is not None
    before, after = (
        f"{side.weight}x{','.join(map(str, side.reps))}"
        for side in (progress.before, progress.after)
    )
    return progress.status, before, after


def test_growth_is_shown_at_the_same_weight() -> None:
    history = weekly(
        pairs(("30", 10)),
        pairs(("35", 5), ("30", 9)),
        pairs(("30", 10)),
        pairs(("30", 10)),
        pairs(("30", 12)),
    )

    assert shown(history) == (Status.GROWING, "30x10", "30x12")


def test_sets_below_the_range_are_no_growth_when_the_ones_within_did_not_improve() -> None:
    plain = sets("20", 10, 10)
    history = weekly(plain, plain, plain, plain, pairs(("20", 10), ("25", 5)))

    assert shown(history)[0] == Status.PLATEAU


def test_reps_above_the_estimate_limit_are_not_overlooked() -> None:
    history = weekly(
        sets("7.5", 14, 14), sets("7.5", 10, 10), sets("7.5", 14, 15), sets("7.5", 11, 8)
    )

    assert shown(history) == (Status.GROWING, "7.5x14", "7.5x15")


def test_a_lighter_weight_never_done_before_is_no_growth() -> None:
    heavy = sets("32.5", 8)
    history = weekly(heavy, heavy, heavy, sets("30", 12))

    assert shown(history)[0] == Status.HOLDING


def test_holding_shows_the_reps_of_the_same_weight() -> None:
    full = sets("20", 9, 9)
    short = sets("20", 9, 8)
    history = weekly(full, full, short, short)

    assert shown(history) == (Status.HOLDING, "20x9,9", "20x9,8")


def test_holding_below_the_range_still_compares_the_same_weight() -> None:
    history = weekly(pairs(("20", 3), ("17.5", 7)), sets("17.5", 6, 6))

    assert shown(history) == (Status.HOLDING, "17.5x7", "17.5x6,6")


def test_a_clearly_heavier_weight_in_the_heavy_range_is_growth() -> None:
    history = tuple(
        Session(TODAY - timedelta(days=ago), pairs(*done), imported=True)
        for ago, done in (
            (24, (("30", 14), ("40", 10), ("60", 8), ("60", 6))),
            (14, (("30", 14), ("40", 12), ("60", 12))),
            (9, (("40", 12), ("50", 12), ("65", 8), ("65", 5))),
            (3, (("40", 14), ("50", 12), ("60", 10), ("65", 7))),
            (0, (("40", 12), ("50", 12), ("70", 7), ("60", 8), ("60", 9))),
        )
    )

    assert shown(history) == (Status.GROWING, "65x8", "70x7")


@pytest.mark.parametrize("heavier", [("25", 5), ("22.5", 6)])
def test_a_heavier_weight_needs_the_heavy_range_and_no_lower_estimate(
    heavier: tuple[str, int],
) -> None:
    plain = sets("20", 12, 12)
    history = weekly(plain, plain, plain, pairs(("20", 12), heavier))

    assert shown(history)[0] == Status.HOLDING
