"""Where an exercise is going: growing, holding or stuck."""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.records import estimate_max
from app.engine.sets import counted_sets, detect_scheme, judged_sets, working_weight
from app.engine.types import Session


class Status(StrEnum):
    GROWING = "growing"
    HOLDING = "holding"
    PLATEAU = "plateau"
    LOW_DATA = "low_data"


@dataclass(frozen=True)
class Progress:
    status: Status
    sessions: tuple[Session, ...]  # the workouts the status was judged by, oldest first


def _best_estimate(sessions: tuple[Session, ...], config: EngineConfig) -> Decimal | None:
    estimates = (estimate_max(f, config) for s in sessions for f in counted_sets(s))
    return max((e for e in estimates if e is not None), default=None)


def _most_reps(sessions: tuple[Session, ...]) -> dict[Decimal, int]:
    """By weight: the most repetitions one workout had at it."""
    best: dict[Decimal, int] = {}
    for session in sessions:
        total: dict[Decimal, int] = {}
        # Working sets only: imported light sets would pass for growth.
        for fact in judged_sets(session, detect_scheme(session)):
            total[fact.weight] = total.get(fact.weight, 0) + fact.reps
        for weight, reps in total.items():
            best[weight] = max(reps, best.get(weight, 0))
    return best


def _grew(sessions: tuple[Session, ...], config: EngineConfig) -> bool:
    """The latest two workouts against the ones before them."""
    split = max(1, len(sessions) - 2)
    earlier, later = sessions[:split], sessions[split:]
    before, now = _best_estimate(earlier, config), _best_estimate(later, config)
    if before is not None and now is not None:
        if now >= before * (1 + config.plateau_growth):
            return True
    elif before is None:
        # No estimate without a positive weight: assistance shrinking is growth too.
        weights = [working_weight(s, detect_scheme(s)) for s in sessions]
        if max(weights[split:]) > max(weights[:split]):
            return True
    done = _most_reps(earlier)
    return any(w in done and reps > done[w] for w, reps in _most_reps(later).items())


def judge_progress(history: tuple[Session, ...], config: EngineConfig) -> Progress:
    """History is oldest first and cut by the caller at the latest break."""
    sessions = tuple(s for s in history if counted_sets(s))[-config.plateau_workouts :]
    if len(sessions) < 2:
        return Progress(Status.LOW_DATA, sessions)
    if _grew(sessions, config):
        return Progress(Status.GROWING, sessions)
    stuck = (
        len(sessions) >= config.plateau_workouts
        and (sessions[-1].day - sessions[0].day).days >= config.plateau_days
    )
    return Progress(Status.PLATEAU if stuck else Status.HOLDING, sessions)
