from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.domain.entities.workout import (
    LoggedSetEntity,
    SetType,
    SetValues,
    WorkoutEntity,
    WorkoutExerciseEntity,
    WorkoutSource,
)
from app.domain.services.journal import Performance, performances, progress_of
from app.domain.services.muscle_volume import set_count
from app.engine.config import EngineConfig
from app.engine.plan import remaining_sets, warmup_sets
from app.engine.progress import Status, judge_progress
from app.engine.records import RecordColor, RecordKind, find_records
from app.engine.suggest import adjust_during_workout, overachieved, suggest
from app.engine.types import Code, Facts, Kind, Scheme, Session, SetFact, Target

CONFIG = EngineConfig()
START = date(2026, 1, 1)
STRAIGHT = Target(Scheme.STRAIGHT, 3, 8, 12)


def fact(weight: str, reps: int, kind: Kind = Kind.WORK, reserve: int | None = None) -> SetFact:
    return SetFact(kind, Decimal(weight), reps, reserve)


def session(day: int, *sets: SetFact) -> Session:
    return Session(START + timedelta(days=day), sets)


def never(_: int) -> bool:
    return False


def test_first_workout_sets_no_records_and_warmups_never_do() -> None:
    history = (
        session(0, fact("20", 10), fact("20", 11)),
        session(3, fact("40", 5, Kind.WARMUP), fact("22.5", 10)),
    )
    first, second = find_records(history, never, CONFIG)
    assert first == [None, None]
    assert second[0] is None
    assert second[1] is not None
    assert second[1].color == RecordColor.GOLD
    assert RecordKind.WEIGHT in second[1].kinds


def test_more_reps_at_a_known_weight_is_a_record() -> None:
    history = (session(0, fact("20", 10)), session(3, fact("20", 12)))
    record = find_records(history, never, CONFIG)[1][0]
    assert record is not None
    assert set(record.kinds) == {RecordKind.REPS, RecordKind.ESTIMATE}


def test_blue_records_after_a_break_until_the_form_returns() -> None:
    history = (
        session(0, fact("60", 8)),
        session(30, fact("50", 8)),  # back: the starting point
        session(33, fact("55", 8)),
        session(36, fact("60", 8)),
        session(39, fact("62.5", 8)),
    )
    marks = find_records(history, lambda index: index == 1, CONFIG)
    assert marks[1] == [None]
    # The blue cup of 55 moves on to 60, which also brings the old form back.
    assert marks[2] == [None]
    returned = marks[3][0]
    assert returned is not None
    assert returned.color == RecordColor.BLUE
    assert returned.form_returned
    gold = marks[4][0]
    assert gold is not None
    assert gold.color == RecordColor.GOLD
    assert not gold.form_returned


def test_only_the_latest_blue_record_of_a_return_stays() -> None:
    history = (
        session(0, fact("60", 8)),
        session(30, fact("40", 8)),  # back: the starting point
        session(33, fact("45", 8), fact("47.5", 8)),
        session(36, fact("50", 8)),
    )
    marks = find_records(history, lambda index: index == 1, CONFIG)
    assert marks[2] == [None, None]
    latest = marks[3][0]
    assert latest is not None
    assert latest.color == RecordColor.BLUE


def test_assisted_weight_records_less_help() -> None:
    history = (session(0, fact("-30", 8)), session(3, fact("-25", 8)))
    record = find_records(history, never, CONFIG)[1][0]
    assert record is not None
    assert record.kinds == (RecordKind.WEIGHT,)


def performance(day: int, *facts: SetFact) -> Performance:
    sets = tuple(
        LoggedSetEntity(
            id=day * 10 + i,
            values=SetValues(SetType(f.kind), f.weight, f.reps, None, None),
            done_at=None,
            client_key=None,
        )
        for i, f in enumerate(facts)
    )
    return Performance(day, START + timedelta(day), sets)


def test_progress_statuses() -> None:
    same = tuple(session(7 * i, fact("20", 10)) for i in range(5))
    assert judge_progress(same, CONFIG).status == Status.PLATEAU
    assert judge_progress(same[:3], CONFIG).status == Status.HOLDING
    assert judge_progress(same[:1], CONFIG).status == Status.LOW_DATA
    heavier = (*same[:4], session(35, fact("22.5", 8)))
    assert judge_progress(heavier, CONFIG).status == Status.GROWING
    more_reps = (*same[:4], session(35, fact("20", 11)))
    assert judge_progress(more_reps, CONFIG).status == Status.GROWING


def test_planned_rows_repeat_last_reps_and_follow_the_chosen_weight() -> None:
    history = (session(0, fact("20", 12), fact("20", 11), fact("20", 10)),)
    suggestion = suggest(Facts(history, STRAIGHT, Decimal("2.5"), START + timedelta(3)), CONFIG)
    rows = remaining_sets(suggestion, history[0], (), None)
    assert [(r.weight, r.reps) for r in rows] == [(Decimal(20), 12), (Decimal(20), 11), (20, 10)]
    done = (fact("25", 9, Kind.WARMUP), fact("17.5", 12))
    rows = remaining_sets(suggestion, history[0], done, None)
    # The next sets repeat what was just done, not what was done last time.
    assert [(r.weight, r.reps) for r in rows] == [(Decimal("17.5"), 12)] * 2
    rows = remaining_sets(suggestion, history[0], (fact("20", 12), fact("20", 9)), None)
    assert [(r.weight, r.reps) for r in rows] == [(Decimal(20), 9)]
    rows = remaining_sets(suggestion, history[0], (fact("20", 6),), None)
    assert [r.reps for r in rows] == [8, 8]  # never below the range


@pytest.mark.parametrize(
    ("sets", "reps"),
    [
        # Reps above the range stay when the weight does.
        ((fact("20", 14), fact("20", 10), fact("20", 9)), [14, 10, 9]),
        # Lighter sets before the working ones do not shift the rows.
        ((fact("10", 15), fact("20", 11), fact("20", 10)), [11, 10, 10]),
        ((fact("20", 12), fact("20", 7), fact("20", 6)), [12, 8, 8]),
    ],
)
def test_rows_start_from_the_sets_done_with_this_weight(
    sets: tuple[SetFact, ...], reps: list[int]
) -> None:
    history = (session(0, *sets),)
    suggestion = suggest(Facts(history, STRAIGHT, Decimal("2.5"), START + timedelta(3)), CONFIG)
    rows = remaining_sets(suggestion, history[0], (), None)
    assert suggestion.weight == Decimal(20)
    assert [r.reps for r in rows] == reps


def test_a_heavy_set_lowers_the_next_rows() -> None:
    history = (session(0, fact("40", 12), fact("40", 12), fact("40", 12)),)
    suggestion = suggest(Facts(history, STRAIGHT, Decimal("2.5"), START + timedelta(3)), CONFIG)
    done = fact("42.5", 6)
    adjustment = adjust_during_workout(done, STRAIGHT, Decimal("2.5"), CONFIG)
    assert adjustment is not None
    assert adjustment.code == Code.TOO_HEAVY
    rows = remaining_sets(suggestion, history[0], (done,), adjustment)
    assert [(r.weight, r.reps) for r in rows] == [(Decimal(40), 8), (Decimal(40), 8)]


def test_pyramid_rows_are_lead_ins_and_one_heavy_set() -> None:
    target = Target(Scheme.PYRAMID, 3, 6, 10)
    history = (session(0, fact("40", 12), fact("50", 12), fact("60", 8)),)
    suggestion = suggest(Facts(history, target, Decimal("2.5"), START + timedelta(3)), CONFIG)
    rows = remaining_sets(suggestion, history[0], (), None)
    assert [r.weight for r in rows] == [Decimal(35), Decimal("47.5"), Decimal(60)]
    assert remaining_sets(suggestion, history[0], history[0].sets, None) == ()


def test_overachieved_needs_a_heavier_set_or_easy_extra_reps() -> None:
    history = (session(0, fact("20", 10)),)
    suggestion = suggest(Facts(history, STRAIGHT, Decimal("2.5"), START + timedelta(3)), CONFIG)
    assert not overachieved(suggestion, (fact("20", 12),), 2)
    assert not overachieved(suggestion, (fact("20", 14),), 2)
    assert overachieved(suggestion, (fact("20", 14, reserve=2),), 2)
    assert overachieved(suggestion, (fact("22.5", 8),), 2)


def test_the_status_survives_a_short_break_but_not_a_long_one() -> None:
    short = [performance(day, fact("40", 10)) for day in (0, 3, 14)]
    status = progress_of(
        short, [START + timedelta(d) for d in (0, 3, 14)], START + timedelta(24), CONFIG
    )
    assert status.status == Status.HOLDING

    days = [START + timedelta(d) for d in (0, 3, 40)]
    long = [performance(day, fact("40", 10)) for day in (0, 3, 40)]
    assert progress_of(long, days, START + timedelta(41), CONFIG).status == Status.LOW_DATA


def test_warmups_lead_up_to_the_working_weight_until_the_first_working_set() -> None:
    plan = warmup_sets(Decimal(60), Decimal("2.5"), (), CONFIG)
    assert [(p.weight, p.reps, p.kind) for p in plan] == [
        (Decimal(30), 8, Kind.WARMUP),
        (Decimal("45"), 4, Kind.WARMUP),
    ]
    one_done = warmup_sets(Decimal(60), Decimal("2.5"), (fact("30", 8, Kind.WARMUP),), CONFIG)
    assert [p.weight for p in one_done] == [Decimal(45)]
    assert warmup_sets(Decimal(60), Decimal("2.5"), (fact("60", 10),), CONFIG) == ()


def test_no_warmups_for_light_weights() -> None:
    assert warmup_sets(Decimal("17.5"), Decimal("2.5"), (), CONFIG) == ()
    assert warmup_sets(None, Decimal("2.5"), (), CONFIG) == ()


def test_light_imported_sets_are_not_counted_in_the_week() -> None:
    done = tuple(
        LoggedSetEntity(i, SetValues(SetType.WORK, Decimal(w), 10, None, None), None, None)
        for i, w in enumerate((20, 60, 60))
    )
    item = WorkoutExerciseEntity(
        id=1,
        exercise_id=7,
        plan=None,
        replaced_exercise_id=None,
        replace_reason=None,
        sets=done,
    )
    workout = WorkoutEntity(
        id=1,
        user_id=1,
        performed_on=START,
        source=WorkoutSource.IMPORT,
        started_at=None,
        finished_at=None,
        program_day_id=None,
        day_name=None,
        feeling=None,
        felt_easier=None,
        note=None,
        break_reason=None,
        rest=None,
        exercises=(item,),
    )

    assert performances([workout], 7)[0].imported
    assert set_count(workout, item) == 2


def test_light_sets_of_an_imported_history_are_not_growth() -> None:
    """FitNotes does not mark warm-ups: more reps with the light weight say nothing."""
    history = tuple(
        Session(START + timedelta(days=day), tuple(fact(w, r) for w, r in sets), imported=True)
        for day, sets in (
            (0, (("20", 12), ("30", 10), ("30", 10))),
            (14, (("20", 14), ("30", 6), ("20", 8))),
            (84, (("20", 14), ("30", 7), ("30", 8))),
        )
    )

    assert judge_progress(history, CONFIG).status != Status.GROWING


def test_r6_an_exercise_left_for_six_weeks_has_too_little_data() -> None:
    done = [performance(day, fact("40", 10)) for day in (0, 7, 14)]
    # The muscles worked all along: only the exercise itself was left out.
    muscles = [START + timedelta(d) for d in range(0, 80, 7)]

    assert progress_of(done, muscles, START + timedelta(55), CONFIG).status == Status.HOLDING
    assert progress_of(done, muscles, START + timedelta(56), CONFIG).status == Status.LOW_DATA

    back = [*done, performance(63, fact("40", 10))]
    assert progress_of(back, muscles, START + timedelta(64), CONFIG).status == Status.LOW_DATA


def test_r5_the_change_shows_the_sets_the_status_was_judged_by() -> None:
    history = (
        session(0, fact("25", 10), fact("22.5", 10)),
        session(7, fact("22.5", 10)),
        session(14, fact("22.5", 11)),
    )
    progress = judge_progress(history, CONFIG)

    assert progress.status == Status.GROWING
    assert progress.before is not None and progress.after is not None
    assert (progress.before.weight, progress.before.reps) == (Decimal("22.5"), (10,))
    assert (progress.after.weight, progress.after.reps) == (Decimal("22.5"), (11,))
