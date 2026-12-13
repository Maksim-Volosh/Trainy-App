"""The honest status: the typical result of the latest workouts against the ones before them."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.engine.config import EngineConfig
from app.engine.progress import LowData, Progress, Status, judge_progress
from app.engine.types import Kind, Session, SetFact

CONFIG = EngineConfig()
START = date(2026, 1, 5)


def sets(*done: tuple[str, int]) -> tuple[SetFact, ...]:
    return tuple(SetFact(Kind.WORK, Decimal(w), r) for w, r in done)


def on(day: str, *done: tuple[str, int]) -> Session:
    return Session(date.fromisoformat(day), sets(*done))


def weekly(*workouts: tuple[SetFact, ...], start: date = START) -> tuple[Session, ...]:
    return tuple(Session(start + timedelta(weeks=i), w) for i, w in enumerate(workouts))


def judge(history: tuple[Session, ...], today: date | None = None) -> Progress:
    return judge_progress(history, today or history[-1].day + timedelta(1), CONFIG)


def test_the_rope_pushdown_stands_still_for_a_year() -> None:
    year = [(("22.5", 12),), (("22.5", 10),), (("20", 12), ("22.5", 11))]
    history = weekly(*(sets(*year[i % 3]) for i in range(40)), sets(("25", 10)))

    progress = judge(history)

    assert progress.status == Status.PLATEAU
    assert progress.since is not None and progress.since < START + timedelta(weeks=3)


def test_ramping_lead_ins_change_nothing() -> None:
    short = weekly(*[sets(("40", 12), ("60", 10), ("70", 8))] * 16)
    long = weekly(*[sets(("20", 12), ("30", 12), ("40", 12), ("70", 8))] * 16)

    assert judge(short).status == judge(long).status == Status.PLATEAU


def test_a_one_off_heavy_single_is_no_growth() -> None:
    usual = sets(("60", 10), ("70", 8))
    history = weekly(*[usual] * 15, sets(("60", 10), ("90", 1)))

    assert judge(history).status == Status.PLATEAU


def test_one_good_day_is_no_growth() -> None:
    history = weekly(*[sets(("70", 8))] * 15, sets(("80", 8)))

    assert judge(history).status == Status.PLATEAU


def test_one_weak_day_does_not_erase_the_growth() -> None:
    weights = ["60"] * 6 + ["65", "65", "40", "65", "65", "65"]
    history = weekly(*(sets((w, 10)) for w in weights))

    progress = judge(history)

    assert progress.status == Status.GROWING
    assert progress.window == 6


def test_a_return_to_form_after_a_bad_stretch_is_no_growth() -> None:
    weights = ["84", "84", "80", "70", "76", "84", "82", "80", "86"]
    history = weekly(*(sets((w, 10)) for w in weights))

    progress = judge(history)

    # The group right before looks low (78 against 83), but a month earlier it was 82.
    assert (progress.status, progress.window) == (Status.HOLDING, 4)


def test_a_decline_is_a_lower_typical_result() -> None:
    history = weekly(*(sets(("70" if i < 6 else "60", 8)) for i in range(12)))

    progress = judge(history)

    assert progress.status == Status.DECLINE
    # The typical result was last at the top while the heavy workouts were still in the window.
    assert progress.since == START + timedelta(weeks=7)
    assert progress.then is not None and progress.now is not None
    assert progress.then.level > progress.now.level


def test_back_after_a_pause_is_judged_by_the_workouts_after_it() -> None:
    before = weekly(*[sets(("70", 8))] * 14)
    back = before[-1].day + timedelta(80)
    weaker = (Session(back, sets(("60", 8))), Session(back + timedelta(3), sets(("60", 9))))

    progress = judge((*before, *weaker))

    assert (progress.status, progress.low_data) == (Status.LOW_DATA, LowData.RETURNING)
    still = weekly(*[sets(("62.5", 8))] * 9, start=back + timedelta(6))
    assert judge((*before, *weaker, *still)).status != Status.DECLINE


def test_a_rep_every_other_week_is_growth() -> None:
    history = weekly(*(sets(("60", 6 + i // 2)) for i in range(16)))

    assert judge(history).status == Status.GROWING


def test_two_and_a_half_kilos_in_six_weeks_is_slow_growth() -> None:
    history = weekly(*(sets(("60" if i < 6 else "62.5", 10)) for i in range(12)))

    progress = judge(history)

    assert (progress.status, progress.window) == (Status.SLOW, 6)


@pytest.mark.parametrize(
    ("workouts", "window"),
    [(6, 3), (7, 3), (8, 4), (9, 4), (10, 5), (11, 5), (12, 6), (13, 6), (30, 6)],
)
def test_the_window_grows_with_the_workouts_up_to_six(workouts: int, window: int) -> None:
    history = weekly(*[sets(("60", 8))] * workouts)

    # 12 workouts a week apart take 77 days: they fit the 16 weeks.
    assert judge(history).window == window


def test_a_few_workouts_tell_only_a_big_change() -> None:
    small = weekly(*[sets(("60", 10))] * 3, *[sets(("62.5", 10))] * 3)
    big = weekly(*[sets(("60", 10))] * 3, *[sets(("67.5", 10))] * 3)

    assert judge(small).status == Status.HOLDING
    assert judge(big).status == Status.GROWING


def test_workouts_too_far_apart_do_not_make_a_window() -> None:
    every_other_week = tuple(
        Session(START + timedelta(weeks=2 * i), sets(("60", 8))) for i in range(12)
    )

    progress = judge(every_other_week)

    # 5 against 5 would take 126 days, over the 16 weeks: 4 against 4 (98 days) fits.
    assert progress.window == 4
    every_three_weeks = tuple(
        Session(START + timedelta(days=27 * i), sets(("60", 8))) for i in range(7)
    )
    assert judge(every_three_weeks).low_data == LowData.FEW


def test_a_pause_of_the_exercise_starts_the_count_again() -> None:
    before = weekly(*[sets(("60", 8))] * 12)
    after = weekly(*[sets(("70", 8))] * 6, start=before[-1].day + timedelta(40))

    progress = judge((*before, *after))

    assert (progress.status, progress.window) == (Status.HOLDING, 3)


def test_holding_turns_into_a_plateau_after_twelve_weeks() -> None:
    assert judge(weekly(*[sets(("60", 8))] * 14)).status == Status.PLATEAU
    assert judge(weekly(*[sets(("60", 8))] * 8)).status == Status.HOLDING


@pytest.mark.parametrize(
    ("history", "later", "reason"),
    [
        (weekly(*[sets(("40", 10))] * 5), 1, LowData.FEW),
        (weekly(*[sets(("40", 10))] * 14), 43, LowData.AWAY),
    ],
)
def test_too_little_to_say(history: tuple[Session, ...], later: int, reason: LowData) -> None:
    progress = judge(history, history[-1].day + timedelta(later))

    assert (progress.status, progress.low_data) == (Status.LOW_DATA, reason)
    assert progress.then is None


def test_warmups_are_left_out_and_the_body_is_added() -> None:
    warmup = SetFact(Kind.WARMUP, Decimal(100), 10)
    history = weekly(*[(warmup, *sets(("0", 8)))] * 14)

    progress = judge_progress(history, history[-1].day, CONFIG, Decimal(60))

    assert progress.now is not None
    assert (progress.status, round(progress.now.level, 2)) == (Status.PLATEAU, Decimal(76))
    assert judge(history).status == Status.LOW_DATA


@pytest.mark.parametrize(("first", "settled"), [("40", 1), ("55", 0)])
def test_a_light_start_after_a_pause_is_not_compared_with(first: str, settled: int) -> None:
    history = weekly(sets((first, 10)), *[sets(("60", 10))] * 8)

    progress = judge_progress(history, history[-1].day, CONFIG, since=history[0].day)

    assert progress.settled == settled
    assert progress.status != Status.GROWING
