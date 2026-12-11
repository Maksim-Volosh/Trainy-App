"""The current stage of training: what came after the latest long pause."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.engine.config import EngineConfig
from app.engine.progress import best_set, strength
from app.engine.types import Session


@dataclass(frozen=True)
class PriorBest:
    """The best set from before the stage, and whether the stage has matched it."""

    day: date
    weight: Decimal
    reps: int
    regained: bool


def stage_start(days: list[date], config: EngineConfig) -> date | None:
    """`days` are all training days, oldest first; None without a long pause among them."""
    for index in range(len(days) - 1, 0, -1):
        if (days[index] - days[index - 1]).days >= config.status_pause_days:
            return days[index]
    return None


def prior_best(
    history: tuple[Session, ...], start: date | None, body: Decimal, config: EngineConfig
) -> PriorBest | None:
    if start is None:
        return None
    best: tuple[Decimal, date, Decimal, int] | None = None
    since = Decimal(0)
    for session in history:
        fact = best_set(session, body, config)
        score = None if fact is None else strength(fact, body, config)
        if fact is None or score is None:
            continue
        if session.day >= start:
            since = max(since, score)
        elif best is None or score > best[0]:
            best = (score, session.day, fact.weight, fact.reps)
    if best is None:
        return None
    return PriorBest(best[1], best[2], best[3], regained=since >= best[0])
