from datetime import date
from decimal import Decimal

from app.domain.entities.workout import HistoryEntry, SetEntity, SetType
from app.domain.services.exercise_graph import graph_points
from app.engine.config import EngineConfig


def s(weight: str, reps: int, kind: SetType = SetType.WORK) -> SetEntity:
    return SetEntity(kind, Decimal(weight), reps, None, None)


def entry(day: int, sets: list[SetEntity], imported: bool = False) -> HistoryEntry:
    return HistoryEntry(day, date(2026, 12, day), tuple(sets), imported)


CONFIG = EngineConfig()


def test_a_point_per_workout_oldest_first_without_warm_ups() -> None:
    history = [
        entry(10, [s("20", 10, SetType.WARMUP), s("60", 8), s("60", 6), s("50", 10)]),
        entry(3, [s("55", 8)]),
    ]
    first, second = graph_points(history, False, CONFIG)
    assert first.day == date(2026, 12, 3) and first.weight == 55
    assert second.weight == 60
    assert second.volume == 60 * 8 + 60 * 6 + 50 * 10
    assert second.reps == 24
    assert second.best_by_reps == {8: Decimal(60), 6: Decimal(60), 10: Decimal(50)}
    # Epley of the best set: 60 x 8 -> 76.0, 60 x 6 -> 72, 50 x 10 -> 66.7
    assert second.estimate is not None and round(second.estimate, 6) == 76


def test_dumbbells_count_twice_in_the_volume_only() -> None:
    [point] = graph_points([entry(3, [s("20", 10)])], True, CONFIG)
    assert point.volume == 400 and point.weight == 20


def test_help_of_a_machine_has_no_estimate_and_no_volume() -> None:
    [point] = graph_points([entry(3, [s("-30", 8)])], False, CONFIG)
    assert point.estimate is None and point.volume == 0


def test_light_unmarked_sets_of_an_import_are_warm_ups() -> None:
    history = [entry(3, [s("20", 10), s("100", 5)], imported=True)]
    [point] = graph_points(history, False, CONFIG)
    assert point.reps == 5 and set(point.best_by_reps) == {5}


def test_a_workout_with_only_warm_ups_is_not_a_point() -> None:
    assert graph_points([entry(3, [s("20", 10, SetType.WARMUP)])], False, CONFIG) == []
