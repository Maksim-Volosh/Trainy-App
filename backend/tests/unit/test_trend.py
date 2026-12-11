from datetime import date, timedelta
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.trend import judge_trend
from app.engine.types import Kind, Session, SetFact

CONFIG = EngineConfig()
TODAY = date(2026, 6, 1)


def sessions(*weights: int, every: int = 7) -> tuple[Session, ...]:
    """One set of five per workout, the last one today."""
    first = TODAY - timedelta(days=every * (len(weights) - 1))
    return tuple(
        Session(first + timedelta(days=every * i), (SetFact(Kind.WORK, Decimal(w), 5),))
        for i, w in enumerate(weights)
    )


def test_no_trend_from_three_workouts() -> None:
    assert judge_trend(sessions(100, 100, 104), TODAY, CONFIG) is None


def test_growth_compares_the_first_and_last_three() -> None:
    trend = judge_trend(sessions(100, 100, 100, 104, 104, 104), TODAY, CONFIG)
    assert trend is not None
    assert trend.change_percent == 4
    assert trend.weeks == 5
    assert len(trend.points) == 6


def test_small_change_is_no_change() -> None:
    trend = judge_trend(sessions(100, 100, 100, 101, 101, 101), TODAY, CONFIG)
    assert trend is not None
    assert trend.change_percent == 0


def test_only_the_last_three_months_count() -> None:
    assert judge_trend(sessions(80, 90, 100, 100, 100, every=40), TODAY, CONFIG) is None
