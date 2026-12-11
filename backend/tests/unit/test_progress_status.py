"""The honest status: training_report.md, section 5. Histories repeat the owner's records."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.engine.config import EngineConfig
from app.engine.progress import LowData, Progress, Status, judge_progress
from app.engine.types import Kind, Session, SetFact
from app.engine.why import SetRole, explain

CONFIG = EngineConfig()
STEP = Decimal("2.5")
START = date(2026, 1, 5)


def sets(*done: tuple[str, int]) -> tuple[SetFact, ...]:
    return tuple(SetFact(Kind.WORK, Decimal(w), r) for w, r in done)


def on(day: str, *done: tuple[str, int]) -> Session:
    return Session(date.fromisoformat(day), sets(*done))


def weekly(*workouts: tuple[SetFact, ...], start: date = START) -> tuple[Session, ...]:
    return tuple(Session(start + timedelta(weeks=i), w) for i, w in enumerate(workouts))


def judge(history: tuple[Session, ...], today: date | None = None) -> Progress:
    return judge_progress(history, today or history[-1].day + timedelta(1), CONFIG)


BENCH = (
    on("2025-12-06", ("60", 8)),
    on("2025-12-20", ("60", 9)),
    on("2026-01-10", ("65", 8)),
    on("2026-01-31", ("65", 9)),
    on("2026-02-28", ("70", 8)),
    on("2026-03-31", ("70", 8)),
    on("2026-04-06", ("70", 9)),
    on("2026-04-18", ("70", 10)),
    on("2026-04-25", ("70", 8)),
    on("2026-05-16", ("70", 8)),
    on("2026-09-01", ("60", 10)),
    on("2026-09-12", ("70", 7)),
    on("2026-09-19", ("70", 6)),
    on("2026-10-05", ("60", 10)),
    on("2026-10-30", ("60", 8)),
    on("2026-11-14", ("65", 8)),
    on("2026-11-20", ("65", 7)),
    # A heavier set than the days before: the old rules called this growth.
    on("2026-11-23", ("70", 7), ("60", 9)),
)


def test_the_bench_is_down_since_spring() -> None:
    progress = judge(BENCH, date(2026, 12, 11))

    assert (progress.status, progress.since) == (Status.DECLINE, date(2026, 4, 18))
    assert progress.then is not None and progress.now is not None
    assert progress.then.level > progress.now.level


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


def test_one_weak_day_does_not_erase_the_growth_of_the_lateral_raise() -> None:
    history = (
        *weekly(*[sets(("7.5", 12))] * 17, start=date(2026, 1, 8)),
        on("2026-05-07", ("7.5", 12), ("6.25", 18)),
        on("2026-05-14", ("6.25", 18)),
        on("2026-09-18", ("7.5", 8)),
        on("2026-09-25", ("7.5", 10)),
        on("2026-10-09", ("8.75", 10)),
        on("2026-10-23", ("7.5", 10)),
        on("2026-11-06", ("7.5", 9)),
        on("2026-11-20", ("7.5", 14), ("7.5", 14)),
        on("2026-11-27", ("7.5", 14), ("7.5", 15)),
        on("2026-12-09", ("7.5", 11), ("7.5", 8)),
    )

    assert judge(history, date(2026, 12, 11)).status in (Status.SLOW, Status.GROWING)


def test_back_after_eighty_days_is_neither_growth_nor_decline() -> None:
    before = weekly(*[sets(("70", 8))] * 14)
    back = before[-1].day + timedelta(80)
    weaker = (Session(back, sets(("60", 8))), Session(back + timedelta(3), sets(("60", 9))))

    progress = judge((*before, *weaker))

    assert (progress.status, progress.low_data) == (Status.LOW_DATA, LowData.RETURNING)
    still = weekly(*[sets(("62.5", 8))] * 9, start=back + timedelta(6))
    assert judge((*before, *weaker, *still)).status == Status.DECLINE


def test_a_rep_every_other_week_is_growth() -> None:
    history = weekly(*(sets(("60", 6 + i // 2)) for i in range(16)))

    assert judge(history).status == Status.GROWING


def test_two_and_a_half_kilos_in_half_a_year_is_slow_growth() -> None:
    history = weekly(*(sets(("60" if i < 20 else "62.5", 10)) for i in range(30)))

    assert judge(history).status == Status.SLOW


def test_holding_turns_into_a_plateau_after_twelve_weeks() -> None:
    history = weekly(*[sets(("60", 8))] * 14)

    assert judge(history).status == Status.PLATEAU
    # A small step up a while ago: not enough to be growth, too fresh to be a plateau.
    step = weekly(*[sets(("70", 8))] * 11, *[sets(("72.5", 8))] * 3)
    assert judge(step).status == Status.HOLDING


@pytest.mark.parametrize(
    ("history", "later", "reason"),
    [
        (weekly(*[sets(("40", 10))] * 5), 1, LowData.FEW),
        (weekly(*[sets(("40", 10))] * 8), 1, LowData.FEW),  # less than twelve weeks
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


@pytest.mark.parametrize(
    "history",
    [
        weekly(*[sets(("60", 10))] * 16),
        weekly(*(sets(("60" if i < 20 else "62.5", 10)) for i in range(30))),
        weekly(*[sets(("-20", 10))] * 16),
    ],
)
def test_a_promised_goal_really_changes_the_status(history: tuple[Session, ...]) -> None:
    today = history[-1].day + timedelta(3)
    body = Decimal(70) if history[0].sets[0].weight < 0 else Decimal(0)
    explanation = explain(history, STEP, today, CONFIG, body)

    assert explanation.goals
    for goal in explanation.goals:
        done = (SetFact(Kind.WORK, goal.weight, goal.reps),)
        extra = tuple(Session(today + timedelta(weeks=i), done) for i in range(goal.workouts))
        after = judge_progress((*history, *extra), extra[-1].day, CONFIG, body)
        assert after.status == goal.becomes != explanation.progress.status


def test_no_goal_is_promised_out_of_a_deep_decline() -> None:
    history = weekly(*[sets(("100", 10))] * 6, *[sets(("60", 10))] * 12)
    explanation = explain(history, STEP, history[-1].day, CONFIG)

    assert explanation.progress.status == Status.DECLINE
    assert explanation.goals == ()
    assert explanation.progress.needed is not None


def test_the_explanation_shows_the_workouts_then_and_now() -> None:
    explanation = explain(BENCH, STEP, date(2026, 12, 11), CONFIG)

    assert [w.day.month for w in explanation.compared] == [2, 3, 4, 4, 10, 11, 11, 11]
    assert [w.latest for w in explanation.compared] == [False] * 4 + [True] * 4
    assert [s.role for s in explanation.compared[-1].sets] == [SetRole.BEST, SetRole.OTHER]


def test_nothing_done_promises_nothing() -> None:
    explanation = explain((), STEP, START, CONFIG)

    assert explanation.goals == () and explanation.compared == ()
