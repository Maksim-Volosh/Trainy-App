"""The examples of the MVP specification, section 8.2, and the edge cases of section 18."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.engine.config import EngineConfig
from app.engine.plan import remaining_sets
from app.engine.suggest import (
    Outcome,
    adjust_during_workout,
    classify_outcome,
    default_target,
    suggest,
    with_taken_weight,
)
from app.engine.types import (
    Addons,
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
)

CONFIG = EngineConfig()
STEP = Decimal("2.5")
TODAY = date(2025, 3, 31)
STRAIGHT = Target(Scheme.STRAIGHT, 3, 8, 12)
ALL_ADDONS = Addons()


def work(weight: str, reps: int, reserve: int | None = None, kind: Kind = Kind.WORK) -> SetFact:
    return SetFact(kind, Decimal(weight), reps, reserve)


def session(days_ago: int, *sets: SetFact) -> Session:
    return Session(TODAY - timedelta(days=days_ago), sets)


def run(
    *sessions: Session,
    target: Target = STRAIGHT,
    reason: BreakReason = BreakReason.REST,
    addons: Addons = ALL_ADDONS,
    step: Decimal = STEP,
) -> Suggestion:
    return suggest(Facts(sessions, target, step, TODAY, reason, addons), CONFIG)


def codes(suggestion: Suggestion) -> list[Code]:
    return [reason.code for reason in suggestion.reasons]


def test_first_time() -> None:
    suggestion = run()

    assert suggestion.weight is None
    assert codes(suggestion) == [Code.FIRST_TIME]
    assert suggestion.flags == (Flag.LOW_DATA,)


def test_only_warmups_count_as_no_history() -> None:
    assert run(session(2, work("20", 12, kind=Kind.WARMUP))).weight is None


def test_top_reached_adds_a_step() -> None:
    suggestion = run(session(3, work("40", 12), work("40", 12), work("40", 12)))

    assert suggestion.weight == Decimal("42.5")
    assert codes(suggestion) == [Code.TOP_REACHED]


def test_steady_sets_at_the_top_add_one_step() -> None:
    # No drop between the sets still adds a single step, never two at once.
    suggestion = run(session(3, work("60", 12), work("60", 12), work("60", 12)))

    assert suggestion.weight == Decimal("62.5")
    assert codes(suggestion) == [Code.TOP_REACHED]


def test_a_drop_between_sets_adds_one_step() -> None:
    suggestion = run(session(3, work("60", 14), work("60", 13), work("60", 12)))

    assert (suggestion.weight, codes(suggestion)) == (Decimal("62.5"), [Code.TOP_REACHED])


def test_otherwise_adds_repetitions() -> None:
    suggestion = run(session(3, work("20", 12), work("20", 11), work("20", 10)))

    assert (suggestion.weight, codes(suggestion)) == (Decimal(20), [Code.ADD_REPS])


def test_a_weight_lowered_from_after_a_failure_is_not_the_working_weight() -> None:
    sets = (
        work("120", 7, kind=Kind.FAILURE),
        work("115", 8, kind=Kind.FAILURE),
        work("110", 10, 1),
    )

    suggestion = run(session(3, *sets))

    # 115 was reached only with nothing left and the weight was lowered after it.
    assert (suggestion.weight, suggestion.main) == (Decimal(110), Code.ADD_REPS)
    reason = suggestion.reasons[-1]
    assert (reason.params["after"], reason.params["done"]) == ("120", "10")


def test_failures_that_were_not_lowered_from_keep_their_weight() -> None:
    held = run(session(3, *[work("100", 8, kind=Kind.FAILURE)] * 3))
    last = run(session(3, work("100", 10), work("100", 9), work("100", 8, kind=Kind.FAILURE)))
    ladder = run(
        session(3, work("80", 12), work("100", 10), work("120", 8, kind=Kind.FAILURE)),
        target=Target(Scheme.PYRAMID, 3, 6, 10),
    )

    assert (held.weight, last.weight, ladder.weight) == (Decimal(100), Decimal(100), Decimal(120))
    assert "after" not in held.reasons[-1].params


def test_a_failure_at_the_top_of_the_range_is_still_a_weight_that_can_be_worked_with() -> None:
    suggestion = run(session(3, work("120", 12, kind=Kind.FAILURE), work("110", 12)))

    assert suggestion.weight == Decimal(120)


def test_drop_sets_and_lighter_sets_do_not_count() -> None:
    suggestion = run(
        session(
            3,
            work("20", 8),
            work("40", 12),
            work("40", 12),
            work("40", 12),
            work("30", 5, kind=Kind.DROP),
        )
    )

    assert suggestion.weight == Decimal("42.5")


def test_at_the_limit_repeats_the_weight() -> None:
    sets = [work("20", 12, kind=Kind.FAILURE)] * 3

    suggestion = run(session(3, *sets))

    assert suggestion.weight == Decimal(20)
    assert codes(suggestion) == [Code.TOP_REACHED, Code.LIMIT_REACHED]


def test_too_easy_adds_weight_early() -> None:
    suggestion = run(session(3, *[work("40", 10, reserve=3)] * 3))

    assert suggestion.weight == Decimal("42.5")
    assert Code.TOO_EASY in codes(suggestion)


def test_reserve_is_silent_without_marks_or_when_switched_off() -> None:
    unmarked = run(session(3, work("20", 10, 3), work("20", 10)))
    switched_off = run(session(3, *[work("20", 10, 3)] * 3), addons=Addons(reserve=False))

    assert unmarked.weight == switched_off.weight == Decimal(20)


def test_first_miss_holds_the_weight() -> None:
    suggestion = run(
        session(6, *[work("20", 12)] * 3),
        session(3, work("22.5", 9), work("22.5", 8), work("22.5", 7)),
    )

    assert suggestion.weight == Decimal("22.5")
    # The weight was just added: tried a second time (the new-weight rule of 2026-12-18).
    assert codes(suggestion)[-1] == Code.NEW_WEIGHT_AGAIN


def test_second_miss_returns_the_previous_weight() -> None:
    missed = [work("22.5", 8), work("22.5", 7)]

    suggestion = run(session(9, *[work("20", 12)] * 3), session(6, *missed), session(3, *missed))

    assert suggestion.weight == Decimal(20)
    assert codes(suggestion)[-1] == Code.NEW_WEIGHT_BACK


def test_pyramid_of_the_owner() -> None:
    last = session(3, work("40", 12), work("50", 12), work("60", 10), work("65", 7))
    target = default_target((last,), is_compound=True, program_scheme=None, config=CONFIG)

    suggestion = run(last, target=target)

    assert target == Target(Scheme.PYRAMID, 3, 6, 10)
    assert suggestion.weight == Decimal(65)
    assert [(s.weight, s.reps) for s in suggestion.lead_ins] == [
        (Decimal("40.0"), 12),
        (Decimal("52.5"), 10),
    ]


@pytest.mark.parametrize(
    ("sets", "scheme"),
    [
        ([work("20", 12)] * 3, Scheme.STRAIGHT),
        ([work("20", 12), work("40", 10), work("40", 9), work("40", 8)], Scheme.STRAIGHT),
        ([work("60", 8), work("50", 10), work("40", 12)], Scheme.STRAIGHT),
        ([work("40", 12), work("50", 10), work("60", 8), work("40", 15)], Scheme.PYRAMID),
    ],
)
def test_scheme_detection(sets: list[SetFact], scheme: Scheme) -> None:
    assert default_target((session(1, *sets),), False, None, CONFIG).scheme == scheme


def test_an_exercise_outside_the_program_takes_the_scheme_of_the_program() -> None:
    ladder = session(1, work("40", 12), work("50", 10), work("60", 8))

    assert default_target((ladder,), False, Scheme.STRAIGHT, CONFIG).scheme == Scheme.STRAIGHT
    assert default_target((ladder,), False, None, CONFIG).scheme == Scheme.PYRAMID


def test_sixteen_days_of_vacation() -> None:
    suggestion = run(session(25, *[work("60", 10)] * 3))

    assert suggestion.weight == Decimal("57.5")
    assert codes(suggestion)[-1] == Code.BREAK_REDUCE
    # 5 % rounded up to the step is 4 % in fact: the text says what was taken off.
    assert suggestion.reasons[-1].params == {"days": "25", "percent": "4", "before": "60", "n": "1"}


@pytest.mark.parametrize(
    ("days", "reason", "weight"),
    [
        (3, BreakReason.INJURY, "100"),  # no adding with an injury, however short the pause
        (6, BreakReason.SICK, "102.5"),
        (20, BreakReason.REST, "102.5"),
        (7, BreakReason.SICK, "100"),
        (20, BreakReason.INJURY, "100"),
        (21, BreakReason.REST, "95"),
        (21, BreakReason.BUSY, "95"),
        (21, BreakReason.SICK, "90"),
        (42, BreakReason.REST, "90"),
        (42, BreakReason.INJURY, "85"),
        (90, BreakReason.REST, "85"),
        (180, BreakReason.REST, "75"),
        (180, BreakReason.SICK, "70"),
    ],
)
def test_break_table(days: int, reason: BreakReason, weight: str) -> None:
    # The last set dropped a little: one step, as the table expects.
    suggestion = run(session(days, work("100", 13), *[work("100", 12)] * 2), reason=reason)

    assert suggestion.weight == Decimal(weight)


def test_injury_always_warns() -> None:
    suggestion = run(session(10, work("50", 10)), reason=BreakReason.INJURY)

    assert Flag.INJURY in suggestion.flags
    assert codes(suggestion)[-1] == Code.INJURY_WARNING


def test_break_after_a_miss_never_raises_the_weight() -> None:
    missed = [work("40", 6)]

    suggestion = run(session(30, work("35", 12)), session(24, *missed), session(21, *missed))

    assert suggestion.weight == Decimal(35)


def test_assisted_break_means_more_help() -> None:
    suggestion = run(session(200, *[work("-30", 10)] * 3), step=Decimal(5))

    assert suggestion.weight == Decimal(-35)


def test_assisted_progression_means_less_help() -> None:
    suggestion = run(session(3, *[work("-60", 12)] * 3), step=Decimal(5))

    assert suggestion.weight == Decimal(-55)


def test_returning_adds_weight_before_the_top() -> None:
    before = session(30, *[work("60", 10)] * 3)
    after = session(3, *[work("55", 9)] * 3)

    suggestion = run(before, after)

    assert suggestion.weight == Decimal("57.5")
    assert codes(suggestion)[-1] == Code.RETURNING


def test_returning_ends_when_the_weight_is_back() -> None:
    suggestion = run(
        session(30, work("60", 10)), session(6, work("60", 9)), session(3, work("55", 9))
    )

    assert suggestion.weight == Decimal(55)


def test_breaks_can_be_switched_off() -> None:
    suggestion = run(session(40, *[work("60", 10)] * 3), addons=Addons(breaks=False))

    assert (suggestion.weight, suggestion.flags) == (Decimal(60), ())


def test_adjusting_during_a_workout() -> None:
    def adjust(fact: SetFact) -> tuple[Code, Decimal | None] | None:
        reason = adjust_during_workout(fact, STRAIGHT, STEP, CONFIG)
        return None if reason is None else (reason.code, reason.weight)

    assert adjust(work("22.5", 7)) == (Code.TOO_HEAVY, Decimal(20))
    assert adjust(work("22.5", 9, kind=Kind.FAILURE)) == (Code.TOO_HEAVY, Decimal(20))
    assert adjust(work("22.5", 12, reserve=4)) == (Code.OFFER_MORE, Decimal(25))
    assert adjust(work("22.5", 10)) is None
    # Two repetitions above the range are enough, whatever was left.
    assert adjust(work("22.5", 14)) == (Code.OFFER_MORE, Decimal(25))
    assert adjust(work("22.5", 14, reserve=0)) == (Code.OFFER_MORE, Decimal(25))
    assert adjust(work("22.5", 13)) is None
    # At the top of the range three in reserve are enough, from its middle four.
    assert adjust(work("22.5", 12, reserve=2)) is None
    assert adjust(work("22.5", 12, reserve=3)) == (Code.OFFER_MORE, Decimal(25))
    assert adjust(work("22.5", 13, reserve=3)) == (Code.OFFER_MORE, Decimal(25))
    assert adjust(work("22.5", 11, reserve=3)) is None
    assert adjust(work("22.5", 10, reserve=4)) == (Code.OFFER_MORE, Decimal(25))
    assert adjust(work("22.5", 9, reserve=4)) is None


def test_outcome_for_the_journal() -> None:
    suggestion = run(session(3, *[work("40", 12)] * 3))

    assert classify_outcome(suggestion.weight, (work("42.5", 8),)) == Outcome.ACCEPTED
    assert classify_outcome(suggestion.weight, (work("45", 8),)) == Outcome.UP
    assert classify_outcome(suggestion.weight, (work("40", 12),)) == Outcome.DOWN
    assert classify_outcome(suggestion.weight, ()) == Outcome.SKIPPED


def test_rotating_an_exercise_out_is_not_a_break() -> None:
    last = session(21, *[work("60", 12)] * 3)
    rows_for_the_same_muscles = tuple(TODAY - timedelta(days=d) for d in (17, 12, 8, 4))

    suggestion = suggest(
        Facts((last,), STRAIGHT, STEP, TODAY, muscle_days=rows_for_the_same_muscles), CONFIG
    )

    assert (suggestion.weight, suggestion.flags) == (Decimal(60), ())
    assert codes(suggestion)[-1] == Code.ROTATION_HOLD


def test_reduction_follows_the_rest_of_the_muscles() -> None:
    last = session(60, *[work("100", 10)] * 3)
    # Trained until 25 days ago, then nothing.
    muscle_days = tuple(TODAY - timedelta(days=d) for d in (55, 45, 35, 30, 25))

    suggestion = suggest(Facts((last,), STRAIGHT, STEP, TODAY, muscle_days=muscle_days), CONFIG)

    assert suggestion.weight == Decimal(95)
    assert suggestion.reasons[-1].params == {
        "days": "25",
        "percent": "5",
        "before": "100",
        "n": "2",
    }


def test_rotation_does_not_start_the_return_after_a_break() -> None:
    muscle_days = tuple(TODAY - timedelta(days=d) for d in (25, 20, 15, 10, 6))

    suggestion = suggest(
        Facts(
            (session(30, work("60", 10)), session(3, work("55", 9))),
            STRAIGHT,
            STEP,
            TODAY,
            muscle_days=muscle_days,
        ),
        CONFIG,
    )

    assert suggestion.weight == Decimal(55)


EVERY = Target(Scheme.STRAIGHT, 3, 8, 12, Progression.EVERY)


def test_every_workout_adds_once_all_sets_are_done() -> None:
    done = run(session(3, *[work("50", 8)] * 3), target=EVERY)
    missed = run(session(3, work("50", 8), work("50", 8), work("50", 7)), target=EVERY)
    at_limit = run(session(3, *[work("50", 8, reserve=0)] * 3), target=EVERY)

    assert (done.weight, codes(done)) == (Decimal("52.5"), [Code.ALL_DONE])
    assert (missed.weight, codes(missed)) == (Decimal(50), [Code.MISSED_ONCE])
    assert (at_limit.weight, codes(at_limit)[-1]) == (Decimal(50), Code.LIMIT_REACHED)


@pytest.mark.parametrize(
    ("days_ago", "reason", "weight", "code"),
    [
        (5, BreakReason.REST, "52.5", Code.TOP_REACHED),
        (5, BreakReason.BUSY, "52.5", Code.TOP_REACHED),
        (10, BreakReason.SICK, "50", Code.SHORT_SICK),
        (5, BreakReason.INJURY, "50", Code.INJURY_WARNING),
        (3, BreakReason.SICK, "52.5", Code.TOP_REACHED),
    ],
)
def test_a_short_pause_after_sickness_does_not_add_weight(
    days_ago: int, reason: BreakReason, weight: str, code: Code
) -> None:
    suggestion = run(session(days_ago, work("50", 13), *[work("50", 12)] * 2), reason=reason)

    assert suggestion.weight == Decimal(weight)
    assert codes(suggestion)[-1] == code


@pytest.mark.parametrize(("sets", "lead_ins"), [(1, 0), (2, 1), (3, 2), (5, 2)])
def test_a_pyramid_keeps_the_number_of_sets(sets: int, lead_ins: int) -> None:
    suggestion = run(session(3, work("60", 8)), target=Target(Scheme.PYRAMID, sets, 6, 10))

    assert len(suggestion.lead_ins) == lead_ins


def options(suggestion: Suggestion) -> list[tuple[Choice, Decimal]]:
    return [(o.choice, o.weight) for o in suggestion.options]


def test_an_easy_workout_also_offers_a_bold_jump() -> None:
    # The last sets dropped a little, so the usual answer is one step.
    suggestion = run(session(3, work("60", 13, reserve=4), *[work("60", 12, reserve=4)] * 2))

    assert suggestion.weight == Decimal("62.5")
    # 60 x (12 + 4) estimates 92; 10 repetitions with 2 left is 65.7, the cap is 66.
    assert options(suggestion) == [(Choice.BOLD, Decimal(65))]


def test_the_bold_jump_is_capped() -> None:
    suggestion = run(session(3, *[work("100", 17, reserve=4)] * 3))

    assert options(suggestion) == [(Choice.BOLD, Decimal(110))]


def test_far_above_the_range_jumps_by_strength_with_a_careful_choice() -> None:
    # 20 repetitions against a top of 12: the weight is far too light.
    suggestion = run(session(3, *[work("100", 20, reserve=4)] * 3))

    assert suggestion.weight == Decimal(115)  # capped at +15 %
    assert suggestion.main == Code.FAR_ABOVE
    assert options(suggestion) == [(Choice.CAREFUL, Decimal("112.5"))]


def test_an_ordinary_top_has_one_choice() -> None:
    assert options(run(session(3, *[work("60", 12, reserve=1)] * 3))) == []


def test_a_big_step_grows_repetitions_first() -> None:
    suggestion = run(session(3, *[work("7.5", 12)] * 3))

    assert (suggestion.weight, suggestion.reps_high) == (Decimal("7.5"), 15)
    assert codes(suggestion)[-1] == Code.MORE_REPS
    assert options(suggestion) == [(Choice.WEIGHT, Decimal(10))]


def test_a_big_step_adds_weight_once_the_extra_repetitions_are_done() -> None:
    suggestion = run(session(3, *[work("7.5", 15)] * 3))

    assert (suggestion.weight, suggestion.reps_high) == (Decimal(10), 12)


def test_a_smaller_plate_makes_the_step_ordinary() -> None:
    suggestion = run(session(3, *[work("15", 12)] * 3), step=Decimal("1.25"))

    assert suggestion.weight == Decimal("16.25")


def test_reserve_counts_when_only_the_last_set_is_marked() -> None:
    sets = (work("40", 10), work("40", 10), work("40", 10, reserve=3))

    assert run(session(3, *sets)).weight == Decimal("42.5")


def test_an_easy_set_during_a_workout_offers_both_jumps() -> None:
    reason = adjust_during_workout(work("60", 12, reserve=4), STRAIGHT, STEP, CONFIG)

    assert reason is not None
    assert reason.weight == Decimal("62.5")
    assert reason.params["bold"] == "65.0"


def after_pause(
    exercise_days: int,
    chest_days: tuple[int, ...] = (),
    reason: BreakReason = BreakReason.REST,
) -> Suggestion:
    """Every set done `exercise_days` ago; `chest_days` ago other exercises loaded the muscles."""
    last = session(exercise_days, work("60", 13), *[work("60", 12)] * 2)
    days = sorted(TODAY - timedelta(days=ago) for ago in (exercise_days, *chest_days))
    return suggest(Facts((last,), STRAIGHT, STEP, TODAY, reason, muscle_days=tuple(days)), CONFIG)


@pytest.mark.parametrize(
    ("exercise_days", "chest_days", "weight"),
    [
        (7, (), "62.5"),  # once a week is an ordinary week
        (9, (), "62.5"),  # a workout moved by a day or two
        (10, (), "62.5"),
        (20, (), "62.5"),  # up to three weeks off changes nothing
        (21, (), "57.5"),
        (7, (3,), "62.5"),  # chest on Wednesday, bench on Monday only
        (13, (3, 8), "62.5"),
        (14, (3, 10), "60"),  # a missed turn of the exercise: no reason to add or reduce
        (28, (3, 10, 17, 24), "60"),
    ],
)
def test_pauses_of_the_exercise_and_of_the_muscle(
    exercise_days: int, chest_days: tuple[int, ...], weight: str
) -> None:
    assert after_pause(exercise_days, chest_days).weight == Decimal(weight)


def test_sickness_still_counts_from_a_week() -> None:
    suggestion = after_pause(7, reason=BreakReason.SICK)

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.SHORT_SICK)


def test_a_set_far_heavier_than_usual_is_left_out() -> None:
    suggestion = run(
        session(6, *[work("120", 10)] * 3),
        session(3, work("140", 3)),
        step=Decimal(5),
        target=STRAIGHT,
    )

    assert suggestion.weight == Decimal(120)
    # By strength it would be 115, less than the usual weight: nothing to choose.
    assert options(suggestion) == []
    assert codes(suggestion)[-1] == Code.OFF_RANGE
    assert suggestion.reasons[-1].params == {"heavy": "140", "reps": "3", "usual": "120"}


def test_a_set_short_of_the_range_among_normal_ones_is_not_the_working_weight() -> None:
    # The owner's rows: every weight once.
    suggestion = run(session(3, work("80", 12), work("120", 10), work("140", 3)), step=Decimal(5))

    assert suggestion.weight == Decimal(120)
    assert Code.OFF_RANGE not in codes(suggestion)


def test_the_usual_weight_may_come_from_an_older_workout() -> None:
    suggestion = run(
        session(6, *[work("100", 10)] * 3), session(3, work("140", 3)), step=Decimal(5)
    )

    assert suggestion.weight == Decimal(100)
    assert options(suggestion) == [(Choice.STRENGTH, Decimal(115))]


def test_more_by_strength_than_the_usual_weight_is_a_choice() -> None:
    suggestion = run(
        session(6, *[work("100", 10)] * 3), session(3, work("140", 6)), step=Decimal(5)
    )

    assert suggestion.weight == Decimal(100)
    assert options(suggestion) == [(Choice.STRENGTH, Decimal(125))]


def test_both_weights_are_reduced_after_a_break() -> None:
    suggestion = run(
        session(28, *[work("100", 10)] * 3), session(25, work("140", 3)), step=Decimal(5)
    )

    # 5 % off both, 100 and 115, rounded up to the step.
    assert suggestion.weight == Decimal(95)
    assert options(suggestion) == [(Choice.STRENGTH, Decimal(110))]


@pytest.mark.parametrize(
    "history",
    [
        # One step up and one repetition short is an ordinary miss.
        (session(6, *[work("60", 12)] * 3), session(3, *[work("62.5", 7)] * 3)),
        # One heavy set among normal ones does not make the working weight.
        (session(3, work("60", 10), work("60", 10), work("100", 3)),),
        # Nothing was ever done within the range: there is no usual weight.
        (session(3, work("140", 3)),),
    ],
)
def test_no_choice_without_a_far_heavier_working_weight(history: tuple[Session, ...]) -> None:
    suggestion = run(*history)

    assert Code.OFF_RANGE not in codes(suggestion)
    assert options(suggestion) == []


def after_going_lighter(
    heavy_days: int = 21,
    muscle_gap: bool = False,
    unwell: tuple[int, ...] = (),
    reason: BreakReason = BreakReason.REST,
) -> Suggestion:
    """25 kg was done `heavy_days` ago; three days ago 20 kg went to the top of the range."""
    history = (
        session(heavy_days, *[work("25", 10)] * 3),
        session(3, *[work("20", 12)] * 3),
    )
    ago = [heavy_days, 3] if muscle_gap else [*range(heavy_days, 3, -7), 3]
    facts = Facts(
        history,
        STRAIGHT,
        Decimal(5),
        TODAY,
        reason,
        muscle_days=tuple(sorted(TODAY - timedelta(days=d) for d in ago)),
        unwell_days=tuple(TODAY - timedelta(days=d) for d in unwell),
    )
    return suggest(facts, CONFIG)


def test_a_weight_lifted_lately_is_no_big_step() -> None:
    suggestion = after_going_lighter()

    assert (suggestion.weight, suggestion.reps_high) == (Decimal(25), 12)
    assert Code.MORE_REPS not in codes(suggestion)


@pytest.mark.parametrize(
    "suggestion",
    [
        after_going_lighter(heavy_days=49),  # more than six weeks ago
        after_going_lighter(unwell=(10,)),  # sick or injured since
        after_going_lighter(reason=BreakReason.SICK),
    ],
)
def test_an_old_weight_is_a_big_step_again(suggestion: Suggestion) -> None:
    assert (suggestion.weight, suggestion.reps_high) == (Decimal(20), 15)
    assert suggestion.options == (Option(Choice.WEIGHT, Decimal(25), 12),)


def test_after_a_break_of_the_muscles_the_old_weight_comes_back() -> None:
    suggestion = after_going_lighter(heavy_days=28, muscle_gap=True)

    assert (suggestion.weight, suggestion.reps_high) == (Decimal(25), 12)
    assert (suggestion.main, suggestion.options) == (Code.RETURNING, ())


def test_illness_before_the_heavy_workout_does_not_count() -> None:
    assert after_going_lighter(unwell=(21,)).weight == Decimal(25)


def test_taking_the_heavier_weight_brings_the_range_back() -> None:
    suggestion = after_going_lighter(heavy_days=49)

    unchanged = with_taken_weight(suggestion, (work("20", 12),))
    taken = with_taken_weight(suggestion, (work("25", 8),))

    assert unchanged == suggestion
    assert (taken.weight, taken.reps_low, taken.reps_high) == (Decimal(25), 8, 12)
    assert (codes(taken)[-1], taken.options) == (Code.TOOK_WEIGHT, ())


def test_equal_sets_of_a_program_all_have_to_reach_the_top() -> None:
    """Lighter sets before the working weight do not turn it into a ladder."""
    done = ((40, 12), (50, 12), (60, 12), (60, 9))
    last = Session(date(2026, 11, 30), tuple(SetFact(Kind.WORK, Decimal(w), r) for w, r in done))
    made = suggest(
        Facts((last,), Target(Scheme.STRAIGHT, 3, 8, 12), Decimal("2.5"), date(2026, 12, 2)),
        EngineConfig(),
    )
    assert (made.main, made.weight) == (Code.ADD_REPS, Decimal(60))


def test_while_repetitions_grow_the_plan_shows_the_top_of_the_range() -> None:
    suggestion = run(session(3, work("60", 8), work("60", 9), work("60", 9)))
    last = session(3, work("60", 8), work("60", 9), work("60", 9))

    assert [p.reps for p in remaining_sets(suggestion, last, (), None)] == [12, 12, 12]
    done = (SetFact(Kind.WORK, Decimal(60), 9),)
    assert [p.reps for p in remaining_sets(suggestion, last, done, None)] == [12, 12]


def test_two_sets_at_the_top_out_of_three_ask_for_the_third() -> None:
    suggestion = run(session(3, work("60", 12), work("60", 12)))

    assert (suggestion.main, suggestion.weight) == (Code.SETS_SHORT, Decimal(60))


def test_two_sets_far_above_the_top_are_enough() -> None:
    suggestion = run(session(3, work("60", 14), work("60", 14)))

    assert (suggestion.main, suggestion.weight) == (Code.TOP_REACHED, Decimal("62.5"))


def on(day: date, *sets: SetFact) -> Session:
    return Session(day, sets)


@pytest.mark.parametrize(
    ("pause", "code", "weight"), [(6, Code.PROVEN, 80), (18, Code.SECURE_FIRST, 60)]
)
def test_a_heavier_weight_of_lately_is_taken_up_unless_a_pause_followed(
    pause: int, code: Code, weight: int
) -> None:
    today = date(2026, 12, 11)
    last = today - timedelta(days=pause)
    history = (
        on(last - timedelta(days=14), work("80", 12), work("80", 8)),
        on(last - timedelta(days=7), work("80", 6), work("80", 10)),
        on(last, work("60", 12), work("60", 9)),
    )

    made = suggest(Facts(history, STRAIGHT, STEP, today), CONFIG)

    assert (made.main, made.weight) == (code, Decimal(weight))
    if code == Code.PROVEN:
        # The words say what the latest workout was and when the heavier weight was done.
        said = made.reasons[-1].params
        assert said["last"] == "60" and said["usual"] == "80"
        assert said["day"] == (last - timedelta(days=14)).isoformat()


def test_one_set_with_a_weight_does_not_prove_it() -> None:
    history = (
        on(date(2026, 12, 1), work("65", 8), work("65", 5)),
        on(date(2026, 12, 8), work("60", 8), work("60", 9), work("60", 9)),
    )

    made = suggest(Facts(history, STRAIGHT, STEP, date(2026, 12, 11)), CONFIG)

    assert made.weight == Decimal(60)


# The exercise left out for long while its muscles worked on.
GAP_SETS = (work("80", 14), work("100", 12), work("90", 14), work("90", 15))


def after_gap(days: int, *sets: SetFact, step: str = "5") -> Suggestion:
    muscles = tuple(TODAY - timedelta(days=d) for d in reversed(range(3, days, 7)))
    last = session(days, *sets)
    facts = Facts((last,), STRAIGHT, Decimal(step), TODAY, muscle_days=muscles)
    return suggest(facts, CONFIG)


def test_one_set_is_a_peak_not_the_working_weight() -> None:
    # 90 had two sets in the range, 100 only one.
    made = after_gap(10, *GAP_SETS)

    assert made.weight == Decimal(95)
    assert codes(made)[-1] == Code.TOP_REACHED


def test_a_pause_of_the_exercise_keeps_the_usual_weight() -> None:
    made = after_gap(100, *GAP_SETS)

    assert (made.weight, made.main) == (Decimal(90), Code.LONG_GAP_HOLD)
    planned = remaining_sets(made, None, (), None)
    assert [(p.weight, p.reps) for p in planned] == [(Decimal(90), 12)] * 3


def test_half_a_year_far_above_the_top_takes_one_step_off_the_usual_weight() -> None:
    made = after_gap(189, *GAP_SETS)

    assert (made.weight, made.main) == (Decimal(85), Code.LONG_GAP_EASE)
    assert Flag.AFTER_BREAK in made.flags


def test_half_a_year_with_sets_near_the_top_takes_two_steps_off() -> None:
    made = after_gap(189, work("100", 12), work("90", 11), work("90", 12), work("90", 12))

    assert (made.weight, made.main) == (Decimal(80), Code.LONG_GAP_EASE)


def test_a_long_pause_of_the_muscles_is_still_the_break_table() -> None:
    last = session(189, *GAP_SETS)
    made = suggest(Facts((last,), STRAIGHT, Decimal(5), TODAY), CONFIG)

    assert made.main == Code.BREAK_REDUCE
