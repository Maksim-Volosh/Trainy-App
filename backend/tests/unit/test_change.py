from datetime import date, timedelta

import pytest

from app.engine.change import Change, advise_change
from app.engine.config import EngineConfig
from app.engine.progress import Status

TODAY = date(2026, 12, 1)
CONFIG = EngineConfig()


def weekly(weeks: int) -> list[date]:
    return [TODAY - timedelta(weeks=n, days=1) for n in range(weeks - 1, -1, -1)]


@pytest.mark.parametrize(
    ("stuck_weeks", "trained_weeks", "expected"),
    [
        (2, 20, None),
        (6, 20, Change.ADD_SET),
        (13, 20, Change.REPLACE),
        (13, 6, Change.ADD_SET),  # not regular for long enough to give up on the exercise
    ],
)
def test_change_by_how_long_it_has_stood(
    stuck_weeks: int, trained_weeks: int, expected: Change | None
) -> None:
    since = TODAY - timedelta(weeks=stuck_weeks)
    days = weekly(trained_weeks)
    assert advise_change(Status.PLATEAU, since, days, TODAY, CONFIG) == expected


def test_irregular_training_comes_first() -> None:
    days = [TODAY - timedelta(days=n) for n in (60, 40, 20)]
    since = TODAY - timedelta(weeks=10)
    assert advise_change(Status.PLATEAU, since, days, TODAY, CONFIG) == Change.REGULAR


def test_nothing_to_change_while_it_grows() -> None:
    assert advise_change(Status.GROWING, None, weekly(20), TODAY, CONFIG) is None
