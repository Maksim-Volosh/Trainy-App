"""Where an exercise is going: growing, holding or stuck."""

from dataclasses import dataclass
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.records import estimate_max
from app.engine.sets import counted_sets, detect_scheme, working_weight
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


def judge_progress(history: tuple[Session, ...], config: EngineConfig) -> Progress:
    """History is oldest first and cut by the caller at the latest break."""
    sessions = tuple(s for s in history if counted_sets(s))[-config.plateau_workouts :]
    if len(sessions) < 2:
        return Progress(Status.LOW_DATA, sessions)
    first, rest = sessions[0], sessions[1:]
    weights = [working_weight(s, detect_scheme(s)) for s in sessions]
    estimates = [
        max(
            (e for f in counted_sets(s) if (e := estimate_max(f, config)) is not None), default=None
        )
        for s in (first, *rest)
    ]
    base, later = estimates[0], [e for e in estimates[1:] if e is not None]
    grew = max(weights[1:]) > weights[0] or (
        base is not None and bool(later) and max(later) >= base * (1 + config.plateau_growth)
    )
    if grew:
        return Progress(Status.GROWING, sessions)
    stuck = len(sessions) >= config.plateau_workouts
    return Progress(Status.PLATEAU if stuck else Status.HOLDING, sessions)
