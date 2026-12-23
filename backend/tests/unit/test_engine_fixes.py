"""One test per bug of the audit of the experimental branch, with its own input."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pytest

from app.application.services.workout_view import NextTimeCode, next_time
from app.engine.config import EngineConfig
from app.engine.plan import remaining_sets, warmup_sets
from app.engine.records import RecordColor, RecordKind, find_records
from app.engine.suggest import adjust_during_workout, suggest
from app.engine.types import (
    BreakReason,
    Choice,
    Code,
    Facts,
    Flag,
    Kind,
    Option,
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


def test_a7_the_bottom_of_the_range_to_failure_on_the_last_set_is_good() -> None:
    assert adjust_during_workout(hard("90", 8), STRAIGHT, STEP, CONFIG, last_set=True) is None
    # Before the last set the next one would fall short, so the weight is lowered.
    early = adjust_during_workout(hard("90", 8), STRAIGHT, STEP, CONFIG)
    assert early is not None and early.code == Code.TOO_HEAVY
    # Falling short of the range on the last set is still too heavy.
    short = adjust_during_workout(hard("90", 7), STRAIGHT, STEP, CONFIG, last_set=True)
    assert short is not None and short.code == Code.TOO_HEAVY


@pytest.mark.parametrize(
    "last",
    [
        (work("90", 11, 1), work("90", 10, 0), hard("90", 8)),
        (work("90", 9), work("90", 8), hard("90", 8)),
        (hard("90", 8), hard("90", 8), hard("90", 8)),
    ],
)
def test_a7_the_bottom_of_the_range_to_failure_keeps_the_weight_for_next_time(
    last: tuple[SetFact, ...],
) -> None:
    suggestion = run(weekly(last))

    assert (suggestion.weight, suggestion.main) == (Decimal(90), Code.ADD_REPS)


def test_a7_a_few_repetitions_offer_lighter_weights_with_the_rest() -> None:
    first = work("25", 8, 1)
    # Three repetitions after eight a minute ago: the rest stays advised, one and two steps
    # lighter are offered, the weight itself is not touched.
    advice = adjust_during_workout(hard("25", 3), STRAIGHT, STEP, CONFIG, first=first, rested=60)
    assert advice is not None
    assert (advice.code, advice.weight) == (Code.REST_MORE, Decimal("25"))
    assert (advice.params["lighter"], advice.params["lighter2"]) == ("22.5", "20.0")
    # Five repetitions: only one step lighter.
    five = adjust_during_workout(
        hard("25", 5), STRAIGHT, STEP, CONFIG, first=work("25", 9), rested=60
    )
    assert five is not None and five.code == Code.REST_MORE
    assert five.params["lighter"] == "22.5" and "lighter2" not in five.params
    # Seven repetitions after twelve are still under the range, but not that few: rest alone.
    seven = adjust_during_workout(
        hard("25", 7), STRAIGHT, STEP, CONFIG, first=work("25", 12), rested=60
    )
    assert seven is not None and seven.code == Code.REST_MORE and "lighter" not in seven.params
    # Without a first set to compare with, three repetitions simply mean too heavy.
    alone = adjust_during_workout(hard("25", 3), STRAIGHT, STEP, CONFIG)
    assert alone is not None and (alone.code, alone.weight) == (Code.TOO_HEAVY, Decimal("22.5"))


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

    assert suggestion.main == Code.TOP_REACHED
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


def test_r2_the_working_weight_is_the_heaviest_one_with_two_sets_in_the_range() -> None:
    suggestion = run(weekly(pairs(("10", 10), ("10", 12), ("15", 10))))

    assert suggestion.weight == Decimal(10)


def test_r2_one_set_is_the_working_weight_when_no_weight_had_two() -> None:
    suggestion = run(weekly(pairs(("10", 10), ("12.5", 10), ("15", 10))))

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

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.SETS_SHORT)


def test_the_one_heavy_set_of_a_pyramid_at_the_top_still_adds_weight() -> None:
    target = Target(Scheme.PYRAMID, 3, 6, 10)
    suggestion = run(weekly(pairs(("40", 12), ("50", 10), ("60", 10))), target)

    assert suggestion.weight == Decimal("62.5")


def test_only_all_planned_sets_at_the_top_add_weight() -> None:
    assert run(weekly(sets("60", 12, 12))).weight == Decimal(60)
    assert run(weekly(sets("60", 12, 12, 12))).weight == Decimal("62.5")


def test_a_session_without_working_sets_does_not_crash() -> None:
    from app.engine.sets import detect_scheme, working_weight

    empty = Session(TODAY, ())
    assert working_weight(empty, Scheme.STRAIGHT, 8, 12) == 0
    assert detect_scheme(empty) == Scheme.STRAIGHT
    run([*timeline((14, sets("60", 10, 10, 10))), empty])


def test_far_miss_lowers_the_weight_by_the_estimate_not_by_one_step() -> None:
    # 140 x 1 against 8-12: one step (137.5) cannot give eight, the estimate (~145 max) says 115.
    single = adjust_during_workout(hard("140", 1), STRAIGHT, STEP, CONFIG)

    assert single is not None and single.code == Code.TOO_HEAVY
    assert single.weight == Decimal("115")
    # Only a few under the bottom stay a step.
    near = adjust_during_workout(hard("60", 6), STRAIGHT, STEP, CONFIG)
    assert near is not None and near.weight == Decimal("57.5")


def test_far_miss_is_never_cut_by_more_than_the_cap() -> None:
    config = replace(CONFIG, far_miss_max_drop=Decimal("0.10"))

    single = adjust_during_workout(hard("140", 1), STRAIGHT, STEP, config)

    assert single is not None and single.weight == Decimal("125")


def test_far_miss_with_a_record_says_so() -> None:
    single = adjust_during_workout(hard("140", 1), STRAIGHT, STEP, CONFIG, record=True)

    assert single is not None and single.params["record"] == "1"


def test_far_miss_far_above_the_plan_goes_back_to_the_plan() -> None:
    # A single of 100 against a plan of 60 x 8-12: the working level is 60, not 82.5.
    single = adjust_during_workout(
        hard("100", 1), STRAIGHT, STEP, CONFIG, planned_weight=Decimal(60)
    )

    assert single is not None and single.weight == Decimal(60)
    # Without a plan above the set the estimate stands.
    lower = adjust_during_workout(hard("100", 1), STRAIGHT, STEP, CONFIG, planned_weight=None)
    assert lower is not None and lower.weight == Decimal("82.5")


def test_three_repetitions_under_the_range_go_two_steps_down() -> None:
    five = adjust_during_workout(hard("100", 5), STRAIGHT, STEP, CONFIG)
    six = adjust_during_workout(hard("100", 6), STRAIGHT, STEP, CONFIG)

    assert five is not None and five.weight == Decimal(95)
    assert six is not None and six.weight == Decimal("97.5")


# Bugs of the audit 2026-12-18 (docs/bags.md): BUG-01, BUG-02, BUG-03


@pytest.mark.parametrize(
    ("done", "expected"),
    [
        (sets("70", 4, 3, 2), "65"),
        (sets("60", 5, 5, 5), "55"),
        (sets("90", 3, 3, 3, 3, 3, 3), "85"),
    ],
)
def test_bug01_a_far_miss_goes_two_steps_down_at_once(
    done: tuple[SetFact, ...], expected: str
) -> None:
    suggestion = run(weekly(done))

    assert (suggestion.weight, suggestion.main) == (Decimal(expected), Code.MISSED_FAR)


def test_bug01_a_near_miss_still_holds_the_weight_once() -> None:
    suggestion = run(weekly(sets("60", 7, 7, 7)))

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.MISSED_ONCE)


def test_bug01_one_tired_set_is_not_a_far_miss() -> None:
    suggestion = run(weekly(sets("60", 8, 8, 4)))

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.MISSED_ONCE)


def test_bug02_sets_past_the_plan_do_not_block_the_step_up() -> None:
    suggestion = run(weekly(sets("60", 12, 12, 12, 4)))

    assert (suggestion.weight, suggestion.main) == (Decimal("62.5"), Code.TOP_REACHED)


def test_bug02_tired_extra_sets_are_no_miss() -> None:
    suggestion = run(weekly(sets("60", 10, 9, 8, 7, 6)))

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.ADD_REPS)


def test_bug03_every_holds_the_weight_with_fewer_sets_than_planned() -> None:
    five = Target(Scheme.STRAIGHT, 5, 5, 5, Progression.EVERY)

    short = run(weekly(sets("80", 5, 5, 5)), five)
    full = run(weekly(sets("80", 5, 5, 5, 5, 5)), five)

    assert (short.weight, short.main) == (Decimal(80), Code.SETS_SHORT)
    assert (full.weight, full.main) == (Decimal("82.5"), Code.ALL_DONE)


def test_bug03_a_beginner_program_also_wants_every_planned_set() -> None:
    suggestion = run(weekly(sets("40", 9, 9)), EVERY)

    assert (suggestion.weight, suggestion.main) == (Decimal(40), Code.SETS_SHORT)


# A new weight gets two workouts to be got used to (owner's rule, 2026-12-18)


def _set(reps: int, reserve: int | None = None, weight: str = "65") -> SetFact:
    kind = Kind.FAILURE if reserve == 0 else Kind.WORK
    return SetFact(kind, Decimal(weight), reps, reserve)


def _adjust(done: SetFact, *, last_set: bool = False, new: bool = True) -> Any:
    return adjust_during_workout(
        done,
        STRAIGHT,
        STEP,
        CONFIG,
        last_set=last_set,
        planned_weight=Decimal(65),
        new_weight_from=Decimal(60) if new else None,
    )


def test_a_new_weight_to_failure_at_the_bottom_of_the_range_gets_no_word() -> None:
    assert _adjust(_set(8, 0)) is None


@pytest.mark.parametrize("reps", [7, 6])
def test_a_new_weight_to_failure_down_to_two_under_the_range_is_fine(reps: int) -> None:
    reason = _adjust(_set(reps, 0))

    assert (reason.code, reason.weight) == (Code.NEW_WEIGHT_OK, Decimal(65))


def test_a_new_weight_far_under_goes_back_to_the_old_one_for_today() -> None:
    reason = _adjust(_set(5, 0))

    assert (reason.code, reason.weight, reason.params["back"]) == (
        Code.TOO_HEAVY,
        Decimal(60),
        "1",
    )


def test_a_weight_that_is_not_new_is_judged_as_before() -> None:
    reason = _adjust(_set(8, 0), new=False)

    assert reason.code == Code.TOO_HEAVY


def test_a_new_weight_with_reps_to_spare_gets_no_word() -> None:
    assert _adjust(_set(10, 2)) is None


def test_the_new_weight_is_tried_again_after_a_workout_with_a_dropped_set() -> None:
    history = weekly(sets("60", 12, 12, 12), (_set(8), _set(6), _set(10, weight="60")))

    assert (run(history).weight, run(history).main) == (Decimal(65), Code.NEW_WEIGHT_AGAIN)


def test_more_reps_at_the_new_weight_keep_it_a_third_time() -> None:
    history = weekly(sets("60", 12, 12, 12), sets("65", 8, 7, 6), sets("65", 9, 8, 7))

    assert (run(history).weight, run(history).main) == (Decimal(65), Code.MISSED_GROWING)


def test_no_growth_at_the_new_weight_goes_back_to_the_old_one() -> None:
    history = weekly(sets("60", 12, 12, 12), sets("65", 8, 7, 6), sets("65", 8, 7, 6))

    assert (run(history).weight, run(history).main) == (Decimal(60), Code.NEW_WEIGHT_BACK)


def test_a_new_weight_missed_once_is_tried_again_with_the_former_one_named() -> None:
    suggestion = run(weekly(sets("60", 12, 12, 12), sets("65", 8, 7, 6)))

    assert (suggestion.weight, suggestion.main) == (Decimal(65), Code.NEW_WEIGHT_AGAIN)
    assert suggestion.reasons[-1].params["former"] == "60"


def test_a_new_weight_done_for_the_range_goes_on_as_usual() -> None:
    suggestion = run(weekly(sets("60", 12, 12, 12), sets("65", 8, 8, 8)))

    assert (suggestion.weight, suggestion.main) == (Decimal(65), Code.ADD_REPS)


def test_growth_at_a_weight_that_is_not_new_does_not_hold_it() -> None:
    history = weekly(sets("60", 8, 8, 8), sets("60", 7, 6, 6), sets("60", 7, 7, 6))

    assert (run(history).weight, run(history).main) == (Decimal("57.5"), Code.MISSED_TWICE)


def test_a_single_miss_names_the_last_good_workout_at_that_weight() -> None:
    history = weekly(
        sets("22.5", 10, 11),
        sets("25", 10, 10, 9),
        (work("25", 8), hard("25", 6), hard("22.5", 10)),
    )

    reason = run(history).reasons[-1]

    assert (reason.code, reason.params["reps"], reason.params["best"]) == (
        Code.MISSED_ONCE,
        "6",
        "10",
    )
    assert reason.params["day"] == (TODAY - timedelta(days=14)).isoformat()


def test_a_drop_still_in_the_range_offers_rest_a_lighter_or_the_same_weight() -> None:
    reason = adjust_during_workout(
        hard("25", 9), STRAIGHT, STEP, CONFIG, first=work("25", 11), rested=60
    )

    assert reason is not None
    assert (reason.code, reason.weight) == (Code.REST_MORE, Decimal(25))
    assert (reason.params["lighter"], reason.params["extra"]) == ("22.5", "60")


def test_after_a_long_rest_another_minute_is_still_offered_with_the_choice() -> None:
    reason = adjust_during_workout(
        hard("25", 9), STRAIGHT, STEP, CONFIG, first=work("25", 11), rested=300
    )

    assert reason is not None and reason.code == Code.REST_MORE
    assert reason.params["extra"] == "60"


def test_the_last_set_gets_no_rest_advice_only_a_word_for_an_extra_set() -> None:
    reason = adjust_during_workout(
        hard("25", 6), STRAIGHT, STEP, CONFIG, first=work("25", 11), rested=60, last_set=True
    )

    assert reason is not None
    assert (reason.code, reason.params["last"]) == (Code.TOO_HEAVY, "1")


def test_the_progress_names_the_exercise_own_pause() -> None:
    from app.engine.progress import judge_progress

    days = [date(2026, 9, 1), *(date(2026, 10, 26) + timedelta(days=7 * i) for i in range(7))]
    history = tuple(Session(day, sets("30", 10)) for day in days)

    progress = judge_progress(history, days[-1], CONFIG, since=date(2026, 9, 1))

    assert (progress.paused_on, progress.back_on) == (date(2026, 9, 1), date(2026, 10, 26))


def test_one_lighter_workout_does_not_move_the_next_suggestion() -> None:
    history = weekly(sets("60", 12, 12, 12), sets("55", 10, 9, 8))

    assert run(history).weight == Decimal("62.5")


def test_two_lighter_workouts_running_follow_the_user_weight() -> None:
    history = weekly(sets("60", 12, 12, 12), sets("55", 10, 9, 8), sets("55", 10, 10, 9))

    assert run(history).weight == Decimal(55)


def test_far_above_the_range_jumps_with_a_careful_two_steps() -> None:
    suggestion = run(weekly(sets("50", 20, 20, 20)))

    assert suggestion.main == Code.FAR_ABOVE
    assert suggestion.weight == Decimal("57.5")
    assert [(o.choice, o.weight) for o in suggestion.options] == [(Choice.CAREFUL, Decimal(55))]


def test_a_heavier_set_in_the_range_counts_toward_the_sets() -> None:
    suggestion = run(weekly((work("60", 12), work("65", 8), work("60", 12))))

    assert suggestion.weight == Decimal("62.5")
    assert suggestion.main == Code.TOP_REACHED


def test_a_descending_ladder_keeps_its_heaviest_weight() -> None:
    assert run(weekly((work("65", 8), work("60", 10), work("55", 12)))).weight == Decimal(65)


def test_the_same_fewer_sets_three_workouts_running_ask_to_plan_them() -> None:
    two = sets("60", 12, 12)
    suggestion = run(weekly(two, two, two))

    assert suggestion.main == Code.SETS_SHORT
    assert suggestion.reasons[-1].params["fewer"] == "2"
    assert "fewer" not in run(weekly(two, two)).reasons[-1].params
    assert run(weekly(two, two, two), replace(STRAIGHT, sets=2)).weight == Decimal("62.5")


def test_the_same_reps_far_under_the_range_twice_ask_about_another_style() -> None:
    five = sets("80", 5, 5, 5, 5, 5)

    once = run(weekly(five))
    twice = run(weekly(five, five))

    assert once.main == Code.MISSED_FAR
    assert twice.main == Code.OTHER_RANGE
    assert twice.weight == Decimal(80)
    assert twice.reasons[-1].params == {"reps": "5", "sets": "5"}
    assert run(weekly(five, sets("77.5", 5, 5, 5, 5, 5))).main == Code.MISSED_FAR


def test_a_set_heavier_than_the_plan_and_short_goes_halfway_back_to_it() -> None:
    advice = adjust_during_workout(
        hard("70", 5), STRAIGHT, STEP, CONFIG, planned_weight=Decimal(60)
    )

    assert advice is not None and advice.weight == Decimal("62.5")


def test_far_above_the_range_in_a_set_offers_a_jump_by_strength() -> None:
    advice = adjust_during_workout(work("40", 20), STRAIGHT, STEP, CONFIG)

    assert advice is not None and advice.code == Code.OFFER_MORE
    assert advice.weight == Decimal(45)
    assert advice.params["careful"] == "42.5"


def test_a_kept_range_after_another_style_works_out_the_weight_for_it() -> None:
    five = sets("80", 5, 5, 5, 5, 5)

    suggestion = run(weekly(five, five), range_kept=True)

    # 80 x 5 estimates 93.3; 8 repetitions with it is 73.7, down to the step.
    assert suggestion.main == Code.MISSED_FAR
    assert suggestion.weight == Decimal("72.5")


def test_a_set_heavier_than_the_plan_never_brings_it_below_the_plan() -> None:
    advice = adjust_during_workout(
        hard("22.5", 6), STRAIGHT, Decimal(5), CONFIG, planned_weight=Decimal(20)
    )

    assert advice is not None and advice.weight == Decimal(20)


def test_a_pyramid_short_at_the_top_goes_two_steps_down_not_to_its_lead_in() -> None:
    pyramid = Target(Scheme.PYRAMID, 4, 6, 10)
    done = (work("40", 10), work("50", 8), work("60", 4), work("60", 3))

    assert run(weekly(done), pyramid).weight == Decimal(55)


def test_far_above_the_range_jumps_two_steps_at_least() -> None:
    suggestion = run(weekly(sets("20", 22, 22, 22)), step="2")

    assert suggestion.weight == Decimal(24)
    assert [(o.choice, o.weight) for o in suggestion.options] == [(Choice.CAREFUL, Decimal(22))]


def test_with_the_body_weight_known_help_and_added_weight_go_by_strength() -> None:
    help_ = run(weekly(sets("-30", 25, 25, 25)), weight_type=WeightType.ASSISTED, body=Decimal(80))
    added = run(weekly(sets("5", 25, 25, 25)), weight_type=WeightType.ADDED, body=Decimal(80))
    short = adjust_during_workout(
        hard("-30", 3),
        STRAIGHT,
        STEP,
        CONFIG,
        weight_type=WeightType.ASSISTED,
        body_weight=Decimal(80),
    )

    assert (help_.main, help_.weight) == (Code.FAR_ABOVE, Decimal("-22.5"))
    assert (added.main, added.weight) == (Code.FAR_ABOVE, Decimal("17.5"))
    assert short is not None and short.weight == Decimal("-37.5")


def test_pain_takes_back_a_weight_heavier_than_before_it() -> None:
    history = weekly(sets("60", 12, 12, 12), sets("65", 8, 8, 8))

    suggestion = run(history, pain=True, pain_since=history[-1].day)

    assert suggestion.weight == Decimal(60)
    assert suggestion.reasons[-1].params["before"] == "60"


@pytest.mark.parametrize("fact", [work("60", 12, 4), work("60", 18), hard("60", 14)])
def test_no_heavier_weight_is_offered_after_the_last_set(fact: SetFact) -> None:
    early = adjust_during_workout(fact, STRAIGHT, STEP, CONFIG)
    assert early is not None and early.code == Code.OFFER_MORE
    assert adjust_during_workout(fact, STRAIGHT, STEP, CONFIG, last_set=True) is None


def _made(weight: str, main: Code, options: tuple[Option, ...] = ()) -> Suggestion:
    return Suggestion(
        Decimal(weight), 8, 15, 3, Scheme.STRAIGHT, (), (), (), options=options, main=main
    )


@pytest.mark.parametrize(
    ("made", "pain", "code"),
    [
        (_made("62.5", Code.TOP_REACHED), False, NextTimeCode.RAISE),
        (_made("60", Code.LIMIT_REACHED), False, NextTimeCode.LIMIT),
        (_made("60", Code.MORE_REPS, (Option(Choice.WEIGHT, Decimal(65), 12),)), False, "big_step"),
        (_made("60", Code.ADD_REPS), True, NextTimeCode.PAIN),
        (_made("60", Code.ADD_REPS), False, NextTimeCode.HOLD),
    ],
)
def test_next_weight_is_promised_only_when_the_engine_adds_it(
    made: Suggestion, pain: bool, code: str
) -> None:
    following = next_time(made, Decimal(60), pain)
    assert following is not None and following.code == code
