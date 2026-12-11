"""Section 4.4 (breaks, personal correction) and 5.6 (the question about a pause)."""

from datetime import date, timedelta
from decimal import Decimal
from itertools import accumulate

import pytest

from app.domain.services.schedule import long_pause
from app.engine.config import EngineConfig
from app.engine.rules import personal_break_share
from app.engine.suggest import suggest
from app.engine.types import (
    BreakReason,
    Code,
    Facts,
    Flag,
    Kind,
    PastExercise,
    PersonalBreak,
    Scheme,
    Session,
    SetFact,
    Suggestion,
    Target,
)

CONFIG = EngineConfig()
TODAY = date(2026, 3, 31)
STRAIGHT = Target(Scheme.STRAIGHT, 3, 8, 12)


def session(ago: int, weight: str, reps: int) -> Session:
    return Session(
        TODAY - timedelta(days=ago),
        tuple(SetFact(Kind.WORK, Decimal(weight), reps) for _ in range(3)),
    )


def run(
    ago: int,
    reason: BreakReason = BreakReason.REST,
    personal: PersonalBreak | None = None,
    reps: int = 10,
) -> Suggestion:
    facts = Facts(
        (session(ago, "60", reps),),
        STRAIGHT,
        Decimal("2.5"),
        TODAY,
        reason,
        personal_break=personal,
    )
    return suggest(facts, CONFIG)


def returns(*after: str) -> PastExercise:
    """Months of 100 x 10, each followed by a 30 day pause and a workout at the given weight."""
    sessions = []
    day = 1000
    for weight in after:
        sessions.append(session(day, "100", 10))
        sessions.append(session(day - 30, weight, 10))
        day -= 60
        # A week later and no pause: the next pair starts from 100 again.
        sessions.append(session(day + 23, "100", 10))
        sessions.append(session(day + 12, "100", 10))
    ordered = tuple(sorted(sessions, key=lambda s: s.day))
    return PastExercise(ordered, tuple(s.day for s in ordered))


def share(past: PastExercise, *unwell: date) -> PersonalBreak | None:
    return personal_break_share([past], unwell, CONFIG)


@pytest.mark.parametrize(
    ("pause", "reason", "weight", "main"),
    [
        (20, BreakReason.REST, "60", Code.ADD_REPS),
        (21, BreakReason.REST, "57.5", Code.BREAK_REDUCE),
        (21, BreakReason.SICK, "55", Code.BREAK_REDUCE),
        (10, BreakReason.SICK, "60", Code.SHORT_SICK),
    ],
)
def test_the_table_of_breaks(pause: int, reason: BreakReason, weight: str, main: Code) -> None:
    suggestion = run(pause, reason)

    assert (suggestion.weight, suggestion.main) == (Decimal(weight), main)
    assert (Flag.AFTER_BREAK in suggestion.flags) == (main == Code.BREAK_REDUCE)


def test_returns_without_losses_leave_nothing_to_reduce() -> None:
    personal = share(returns("102.5", "105", "105"))
    assert personal == PersonalBreak(Decimal(0), 3)

    suggestion = run(30, personal=personal, reps=12)

    assert (suggestion.weight, suggestion.main) == (Decimal(60), Code.BREAK_REDUCE_PERSONAL)
    assert suggestion.reasons[-1].params["times"] == "3"
    assert Flag.AFTER_BREAK not in suggestion.flags
    assert suggestion.would_be is not None and suggestion.would_be > Decimal(60)


def test_it_is_said_even_when_progression_would_not_add() -> None:
    suggestion = run(30, personal=PersonalBreak(Decimal(0), 5))

    assert (suggestion.main, suggestion.would_be) == (Code.BREAK_REDUCE_PERSONAL, None)


def test_heavy_losses_never_reduce_more_than_the_table() -> None:
    personal = share(returns("80", "80", "80"))
    assert personal == PersonalBreak(Decimal("0.2"), 3)

    suggestion = run(30, personal=personal)

    assert (suggestion.weight, suggestion.main) == (Decimal("57.5"), Code.BREAK_REDUCE)


def test_small_losses_reduce_less_than_the_table() -> None:
    suggestion = run(89, personal=PersonalBreak(Decimal("0.05"), 4))

    assert (suggestion.weight, suggestion.main) == (Decimal("57.5"), Code.BREAK_REDUCE_PERSONAL)
    assert Flag.AFTER_BREAK in suggestion.flags


def test_two_returns_are_too_few() -> None:
    assert share(returns("100", "100")) is None


def test_returns_after_sickness_do_not_count() -> None:
    past = returns("100", "100", "100")
    first_back = past.sessions[1].day

    assert share(past, first_back) is None


@pytest.mark.parametrize("reason", [BreakReason.SICK, BreakReason.INJURY])
def test_the_correction_is_for_rest_only(reason: BreakReason) -> None:
    personal = PersonalBreak(Decimal(0), 3)

    assert run(30, reason, personal).weight == run(30, reason).weight


def trained(*gaps: int, since: int) -> list[date]:
    """Training days with these gaps, the latest `since` days before today."""
    offsets = [0, *accumulate(gaps)]
    start = TODAY - timedelta(days=offsets[-1] + since)
    return [start + timedelta(days=offset) for offset in offsets]


@pytest.mark.parametrize(
    ("gaps", "since", "asked"),
    [
        ((3, 4, 3, 4, 3, 4, 3, 4), 6, False),
        ((3, 4, 3, 4, 3, 4, 3, 4), 7, True),
        ((7,) * 8, 8, False),
        ((7,) * 8, 11, True),
        # Fewer than 4 gaps: no norm of their own yet.
        ((14, 14, 14), 7, True),
        ((), 6, False),
    ],
)
def test_a_pause_is_asked_about_when_long_for_this_user(
    gaps: tuple[int, ...], since: int, asked: bool
) -> None:
    assert long_pause(trained(*gaps, since=since), TODAY, CONFIG) is asked


def test_nobody_is_asked_before_the_first_workout() -> None:
    assert not long_pause([], TODAY, CONFIG)


@pytest.mark.parametrize(("ago", "weight"), [(89, "60"), (90, "52.5"), (200, "45")])
def test_past_pauses_say_nothing_about_a_pause_of_three_months(ago: int, weight: str) -> None:
    made = run(ago, personal=PersonalBreak(Decimal(0), 5))

    assert made.weight == Decimal(weight)
    assert (Code.BREAK_REDUCE_PERSONAL in [r.code for r in made.reasons]) is (ago < 90)


@pytest.mark.parametrize(
    ("last", "muscle_days", "weight", "main"),
    [
        # A summer pause the muscles have long worked off: only the exercise was left out, for
        # half a year; sets that were not far above the top give two steps less.
        (189, (101, 94, 80, 66, 52, 45, 38, 31, 24, 17, 10, 3), "55", Code.LONG_GAP_EASE),
        # A long pause right before today.
        (189, (), "45", Code.BREAK_REDUCE),
        # A long pause that ended lately, with other exercises since.
        (200, (10, 3), "45", Code.BREAK_REDUCE),
    ],
)
def test_only_a_recent_pause_of_the_muscles_lowers_the_weight(
    last: int, muscle_days: tuple[int, ...], weight: str, main: Code
) -> None:
    facts = Facts(
        (session(last, "60", 12),),
        STRAIGHT,
        Decimal("2.5"),
        TODAY,
        muscle_days=tuple(TODAY - timedelta(days=ago) for ago in muscle_days),
    )

    suggestion = suggest(facts, CONFIG)

    assert (suggestion.weight, suggestion.main) == (Decimal(weight), main)


@pytest.mark.parametrize(("since", "returning"), [(4, True), (5, False)])
def test_the_way_back_ends_after_a_few_workouts(since: int, returning: bool) -> None:
    after = [session(3 + 7 * i, "60", 9) for i in reversed(range(since))]
    history = (session(80, "70", 10), *after)

    suggestion = suggest(Facts(history, STRAIGHT, Decimal("2.5"), TODAY), CONFIG)

    assert (suggestion.main == Code.RETURNING) is returning
