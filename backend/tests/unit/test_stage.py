"""The current stage after a long pause, and the computed reasons of standing still."""

from datetime import date, timedelta
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.progress import LowData, Status, judge_progress
from app.engine.reasons import ReasonCode, StageFacts, reasons
from app.engine.stage import prior_best, stage_start
from app.engine.types import Kind, Session, SetFact

CONFIG = EngineConfig()
D = date.fromisoformat


def one(day: str, weight: str, reps: int) -> Session:
    return Session(D(day), (SetFact(Kind.WORK, Decimal(weight), reps),))


def days(*values: str) -> list[date]:
    return [D(v) for v in values]


def test_a_single_summer_workout_between_pauses_starts_no_stage() -> None:
    trained = days("2026-06-06", "2026-06-13", "2026-07-16", "2026-09-01", "2026-09-08")

    assert stage_start(trained, CONFIG) == D("2026-09-01")


def test_without_a_long_pause_the_stage_is_the_whole_history() -> None:
    assert stage_start(days("2026-09-01", "2026-09-28", "2026-10-02"), CONFIG) is None


def test_only_the_stage_is_judged() -> None:
    before = tuple(one(f"2026-0{m}-{d:02}", "70", 10) for m in (3, 4, 5) for d in (1, 11, 21))
    since = tuple(
        Session(D("2026-09-01") + timedelta(weeks=i), one("2026-09-01", "60", 8).sets)
        for i in range(14)
    )
    history = (*before, *since)

    stage = judge_progress(history, D("2026-12-05"), CONFIG, since=D("2026-09-01"))
    whole = judge_progress(history, D("2026-12-05"), CONFIG)

    assert (stage.status, stage.since) == (Status.PLATEAU, D("2026-09-01"))
    assert len(stage.points) == 14
    # A pause of the exercise ends the run that is judged: the old workouts do not count.
    assert (whole.status, whole.since) == (Status.PLATEAU, D("2026-09-01"))
    assert len(whole.points) == len(history)


def test_too_short_a_stage_says_how_often_it_was_done() -> None:
    history = tuple(one(f"2026-11-{d:02}", "60", 8) for d in (2, 9, 16, 23))

    found = judge_progress(history, D("2026-11-24"), CONFIG, since=D("2026-11-01"))

    assert (found.status, found.low_data, len(found.points)) == (Status.LOW_DATA, LowData.FEW, 4)


def test_growth_within_a_stage_needs_no_twelve_weeks_before_it() -> None:
    history = tuple(
        Session(D("2026-09-01") + timedelta(weeks=i), one("2026-09-01", "60", 6 + i // 2).sets)
        for i in range(12)
    )

    assert judge_progress(history, D("2026-11-20"), CONFIG, since=history[0].day).status == (
        Status.GROWING
    )


def test_the_best_set_before_the_pause_is_remembered_until_matched() -> None:
    history = (one("2026-04-18", "70", 10), one("2026-09-12", "70", 7))

    prior = prior_best(history, D("2026-09-01"), Decimal(0), CONFIG)
    assert prior is not None
    assert (prior.weight, prior.reps, prior.day, prior.regained) == (
        Decimal(70),
        10,
        D("2026-04-18"),
        False,
    )
    back = prior_best((*history, one("2026-10-01", "70", 10)), D("2026-09-01"), Decimal(0), CONFIG)
    assert back is not None and back.regained
    assert prior_best(history, None, Decimal(0), CONFIG) is None


def facts(**changed: object) -> StageFacts:
    quiet: dict[str, object] = {
        "pause_days": None,
        "start": None,
        "per_week": Decimal(3),
        "longest_gaps": (4, 4),
        "weeks": 10,
        "done": 10,
        "muscle": "chest",
        "planned_sets": Decimal(12),
        "weights": (Decimal(60),) * 6,
        "planned_share": None,
        "regained": True,
    }
    return StageFacts(**{**quiet, **changed})  # type: ignore[arg-type]


def codes(found: StageFacts) -> list[ReasonCode]:
    return [r.code for r in reasons(found, CONFIG)]


def test_nothing_to_blame_gives_no_reason() -> None:
    assert reasons(facts(), CONFIG) == ()


def test_each_reason_comes_from_its_own_fact() -> None:
    back = facts(pause_days=47, start=D("2026-09-01"), regained=False)
    assert codes(back) == [ReasonCode.BREAK]
    assert codes(facts(per_week=Decimal("1.4"))) == [ReasonCode.IRREGULAR]
    assert codes(facts(longest_gaps=(17, 9))) == [ReasonCode.IRREGULAR]
    assert codes(facts(done=4)) == [ReasonCode.RARE]
    assert codes(facts(planned_sets=Decimal("3.5"))) == [ReasonCode.VOLUME]
    jumping = tuple(map(Decimal, (60, 65, 60, 70, 60, 65)))
    assert codes(facts(weights=jumping)) == [ReasonCode.JUMPS]
    assert codes(facts(weights=tuple(map(Decimal, (60, 60, 65, 65, 70, 70))))) == []
    assert codes(facts(planned_share=55)) == [ReasonCode.SKIPPED]


def test_at_most_three_reasons_the_most_important_first() -> None:
    everything = facts(
        pause_days=47,
        start=D("2026-09-01"),
        regained=False,
        per_week=Decimal(1),
        done=2,
        planned_sets=Decimal(2),
        planned_share=40,
    )

    assert codes(everything) == [ReasonCode.BREAK, ReasonCode.IRREGULAR, ReasonCode.RARE]
