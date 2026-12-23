"""More repetitions at the same weight: docs/progression_plan.md, section 9."""

import pytest

from app.domain.services.progress_message import ProgressLine, progress_message
from app.engine.progress import Status
from app.engine.trend import RepsDirection, reps_trend, reps_wins, shown_status
from tests.unit.test_even_targets import CONFIG, day, weekly


def test_more_reps_over_several_workouts() -> None:
    history = weekly((12, 9, 7), (10, 9), (11, 9, 8), (12, 10, 8), (10, 10, 10))
    trend = reps_trend(history, CONFIG)

    assert trend is not None
    assert (trend.direction, trend.now - trend.then) == (RepsDirection.UP, 2)
    assert len(trend.workouts) == 5


@pytest.mark.parametrize(
    ("done", "direction"),
    [
        (((12, 10, 8), (12, 10, 8), (12, 10, 8)), RepsDirection.FLAT),
        (((12, 10, 8), (12, 10, 8), (11, 10, 8)), RepsDirection.FLAT),  # one rep is noise
        (((12, 10, 8), (12, 10, 8), (10, 10, 8)), RepsDirection.DOWN),
        (((12, 12, 12), (12, 12, 12), (12, 12)), RepsDirection.FLAT),  # fewer sets: not a fall
        (((10, 10), (10, 10), (10, 10, 10)), RepsDirection.FLAT),  # one more set: no gain
    ],
)
def test_the_direction(done: tuple[tuple[int, ...], ...], direction: RepsDirection) -> None:
    trend = reps_trend(weekly(*done), CONFIG)

    assert trend is not None and trend.direction == direction


def test_only_the_latest_weight_is_compared() -> None:
    history = (day(12, 12, 12, 12, weight="50"), day(8, 10, 9), day(4, 10, 10))

    assert reps_trend(history, CONFIG) is None
    assert reps_trend(history, CONFIG, minimum=2) is not None


@pytest.mark.parametrize("status", list(Status))
@pytest.mark.parametrize("direction", [*RepsDirection, None])
def test_the_status_shown(status: Status, direction: RepsDirection | None) -> None:
    trend = None
    if direction is not None:
        made = reps_trend(weekly((10, 10), (10, 10), (10, 10)), CONFIG)
        assert made is not None
        trend = made.__class__(**{**made.__dict__, "direction": direction})
    softened = (status == Status.PLATEAU and direction == RepsDirection.UP) or (
        status == Status.DECLINE and direction in (RepsDirection.UP, RepsDirection.FLAT)
    )

    assert shown_status(status, trend) == (Status.HOLDING if softened else status)


@pytest.mark.parametrize(
    ("steady", "head", "calm"),
    [("flat", "Держится", False), (None, "Немного просело", True)],
)
def test_a_dip_with_the_reps_held_is_not_told_as_one(
    steady: str | None, head: str, calm: bool
) -> None:
    line = ProgressLine("Жим", "growing", "holding", steady=steady)
    text = progress_message([line], "ru")

    assert text is not None and head in text
    assert ("Так бывает" in text) is calm


def test_wins_are_the_workouts_with_more_reps_than_before() -> None:
    history = weekly((10, 9, 9), (10, 10, 9), (10, 9, 9), (10, 9, 9, 5))

    wins = reps_wins(history, CONFIG)

    assert [
        (day.toordinal() - history[0].day.toordinal(), w.then, w.now) for day, w in wins.items()
    ] == [(4, 28, 29)]


def test_single_sets_of_a_ladder_are_not_compared() -> None:
    history = (day(12, 12), day(8, 10, 9, 7), day(4, 11, 9, 8))

    assert reps_trend(history, CONFIG) is None
