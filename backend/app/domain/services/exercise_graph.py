"""One point per workout for the graph of an exercise."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.entities.workout import HistoryEntry, SetType
from app.engine.config import IMPORT_WARMUP_SHARE, EngineConfig
from app.engine.trend import RepsWin


@dataclass(frozen=True)
class GraphPoint:
    workout_id: int | None
    day: date
    estimate: Decimal | None  # the estimated one-rep maximum of the best set
    weight: Decimal  # the heaviest set
    volume: Decimal  # weight x repetitions of all sets, kg
    reps: int  # all repetitions
    best_by_reps: dict[int, Decimal]  # the heaviest weight done for exactly this many
    sets: list[tuple[Decimal, int]]  # (weight, reps) of the counted sets, in order
    estimate_from: tuple[Decimal, int] | None  # the set the estimate was taken from
    light_week: bool = False  # done lighter on purpose
    win: RepsWin | None = None  # more repetitions than before at the same weight


def _estimate(weight: Decimal, reps: int, config: EngineConfig) -> Decimal | None:
    """Epley, as everywhere: meaningless without weight or for long sets."""
    if weight <= 0 or not 0 < reps <= config.estimate_max_reps:
        return None
    return weight * (1 + Decimal(reps) / 30)


def graph_points(history: list[HistoryEntry], pair: bool, config: EngineConfig) -> list[GraphPoint]:
    """Oldest first. Warm-ups do not count, nor the light unmarked sets of an import.

    `pair`: a weight is of one dumbbell, so the volume counts it twice.
    """
    points = []
    for entry in sorted(history, key=lambda e: e.performed_on):
        sets = [s for s in entry.sets if s.type != SetType.WARMUP]
        heaviest = max((s.weight for s in sets), default=Decimal(0))
        if entry.imported and heaviest > 0:
            sets = [s for s in sets if s.weight >= heaviest * IMPORT_WARMUP_SHARE]
        if not sets:
            continue
        estimated = [(e, s) for s in sets if (e := _estimate(s.weight, s.reps, config)) is not None]
        top = max(estimated, key=lambda pair: pair[0], default=None)
        by_reps: dict[int, Decimal] = {}
        for s in sets:
            if s.reps > 0 and s.weight > by_reps.get(s.reps, s.weight - 1):
                by_reps[s.reps] = s.weight
        points.append(
            GraphPoint(
                workout_id=entry.workout_id,
                day=entry.performed_on,
                estimate=top[0] if top else None,
                weight=max(s.weight for s in sets),
                volume=sum((max(s.weight, Decimal(0)) * s.reps for s in sets), Decimal(0))
                * (2 if pair else 1),
                reps=sum(s.reps for s in sets),
                best_by_reps=by_reps,
                sets=[(s.weight, s.reps) for s in sets],
                estimate_from=(top[1].weight, top[1].reps) if top else None,
                light_week=entry.light_week,
            )
        )
    return points
