"""How the estimated maximum of an exercise moved over the last months."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.engine.config import EngineConfig
from app.engine.records import estimate_max
from app.engine.sets import counted_sets
from app.engine.types import Session


@dataclass(frozen=True)
class Trend:
    points: tuple[tuple[date, Decimal], ...]  # the best estimate of each workout, oldest first
    change_percent: int  # zero when the change cannot be told from noise
    weeks: int


def _mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / len(values)


def judge_trend(history: tuple[Session, ...], today: date, config: EngineConfig) -> Trend | None:
    """History is oldest first; None while there is too little to draw."""
    since = today - timedelta(days=config.trend_days)
    points: list[tuple[date, Decimal]] = []
    for session in history:
        if session.day < since:
            continue
        estimates = (estimate_max(f, config) for f in counted_sets(session))
        best = max((e for e in estimates if e is not None), default=None)
        if best is not None:
            points.append((session.day, best))
    if len(points) < config.trend_min_workouts:
        return None
    values = [value for _, value in points]
    edge = config.trend_edge
    change = _mean(values[-edge:]) / _mean(values[:edge]) - 1
    if abs(change) < config.plateau_growth:
        change = Decimal(0)
    weeks = max(1, round((points[-1][0] - points[0][0]).days / 7))
    return Trend(
        tuple(points), int((change * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)), weeks
    )
