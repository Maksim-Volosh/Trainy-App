"""The cups of the exercise history: only those not beaten by a later set."""

from datetime import date, timedelta
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.records import RecordColor, find_records, standing_records
from app.engine.types import Kind, Session, SetFact

CONFIG = EngineConfig()
START = date(2026, 1, 5)


def day(index: int, *sets: tuple[str, int]) -> Session:
    return Session(
        START + timedelta(days=index * 3),
        tuple(SetFact(Kind.WORK, Decimal(w), r) for w, r in sets),
    )


def cups(history: tuple[Session, ...]) -> list[list[RecordColor | None]]:
    marks = standing_records(history, find_records(history, lambda _: False, CONFIG))
    return [[m.color if m else None for m in per_set] for per_set in marks]


def test_a_cup_stays_only_on_the_best_at_its_weight() -> None:
    history = (
        day(0, ("20", 12)),
        day(1, ("22.5", 10)),
        day(2, ("22.5", 12), ("22.5", 8)),
        day(3, ("22.5", 13)),
    )

    marks = find_records(history, lambda _: False, CONFIG)
    assert marks[2][0] is not None  # at the time it was a record

    assert cups(history) == [[None], [None], [None, None], [RecordColor.GOLD]]


def test_a_best_at_another_weight_keeps_its_cup() -> None:
    history = (
        day(0, ("17.5", 14)),
        day(1, ("20", 12)),
        day(2, ("20", 16)),
        day(3, ("22.5", 12)),
        day(4, ("22.5", 13)),
        day(5, ("17.5", 16)),
    )

    gold = [[c for c in marks] for marks in cups(history)]

    assert [marks == [RecordColor.GOLD] for marks in gold] == [
        False,
        False,
        True,
        False,
        True,
        True,
    ]


def test_a_heavier_set_with_as_many_repetitions_beats_the_lighter_one() -> None:
    history = (day(0, ("15", 12)), day(1, ("15", 14)), day(2, ("17.5", 14)))

    assert cups(history)[1] == [None]
    assert cups(history)[2] == [RecordColor.GOLD]


def test_matching_the_old_best_after_a_break_is_no_gold_cup() -> None:
    history = (
        day(0, ("40", 10)),
        day(1, ("60", 12)),
        day(2, ("60", 12)),
        day(30, ("60", 12), ("60", 12)),
    )
    marks = find_records(history, lambda index: index == 3, CONFIG)
    last = marks[3]
    assert last[0] is not None
    assert last[0].color == RecordColor.FORM and last[0].form_returned and not last[0].kinds
    assert last[1] is None


def test_a_record_after_a_break_says_how_long_it_was_and_what_was_matched() -> None:
    history = (
        day(0, ("40", 10)),
        day(1, ("60", 12)),
        day(30, ("60", 12)),
    )
    marks = find_records(history, lambda index: index == 2, CONFIG, lambda _: 29)
    form = marks[2][0]
    assert form is not None
    assert form.break_days == 29 and form.returned_on == history[2].day
    assert (form.best_weight, form.best_reps) == (Decimal("60"), 12)


def test_the_first_workout_after_a_break_only_sets_the_starting_point() -> None:
    history = (
        day(0, ("100", 10)),
        day(10, ("80", 10)),
        day(11, ("85", 6)),
    )
    marks = find_records(history, lambda index: index == 1, CONFIG)
    assert marks[1] == [None]
    blue = marks[2][0]
    assert blue is not None and blue.color == RecordColor.BLUE


def test_a_cup_in_the_workout_leaves_out_the_form_returned_mark() -> None:
    history = (
        day(0, ("100", 3)),
        day(30, ("100", 3), ("100", 5)),
    )
    marks = find_records(history, lambda index: index == 1, CONFIG)
    colors = [m.color if m else None for m in marks[1]]
    assert RecordColor.GOLD in colors
    assert RecordColor.FORM not in colors
