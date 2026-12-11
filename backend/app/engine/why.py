"""What a progress status rests on, and what would count as growth next time."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.progress import (
    Progress,
    Status,
    best_estimate_of,
    comparison_pools,
    hard_sets,
    judge_progress,
    reps_low_of,
    split_at,
)
from app.engine.sets import counted_sets, observed_step
from app.engine.types import Kind, Session, SetFact

# How far a next goal is looked for.
_MOST_REPS = 15
_MOST_STEPS = 6


class SetRole(StrEnum):
    DECIDING = "deciding"  # the status was decided by it
    COUNTED = "counted"
    WARMUP = "warmup"  # a warm-up or a drop set
    LIGHT = "light"  # far weaker than the best of the workout: a lead-in
    SHORT = "short"  # below the repetition range


@dataclass(frozen=True)
class MarkedSet:
    fact: SetFact
    role: SetRole


@dataclass(frozen=True)
class Compared:
    day: date
    latest: bool  # one of those compared with the earlier ones
    reps_low: int
    sets: tuple[MarkedSet, ...]


@dataclass(frozen=True)
class Goal:
    """One set that would make the status "growing"."""

    weight: Decimal
    reps: int


@dataclass(frozen=True)
class Explanation:
    progress: Progress
    compared: tuple[Compared, ...]  # oldest first
    # The best estimated maximum of each side, as the estimate rule compares them.
    estimate_before: Decimal | None
    estimate_after: Decimal | None
    goals: tuple[Goal, ...]  # more repetitions first, then more weight
    already: bool  # growing after the next workout whatever is done in it


def _mark(
    session: Session, progress: Progress, ranged: bool, config: EngineConfig
) -> tuple[MarkedSet, ...]:
    """`ranged` is whether sets below the range are left out of the comparison."""
    deciding: Counter[tuple[Decimal, int]] = Counter()
    for side in (progress.before, progress.after):
        if side is not None and side.day == session.day:
            deciding |= Counter((side.weight, reps) for reps in side.reps)
    counted = counted_sets(session)
    hard = hard_sets(session, config) if counted else []
    marked = []
    for fact in session.sets:
        key = (fact.weight, fact.reps)
        if fact.kind not in (Kind.WORK, Kind.FAILURE):
            role = SetRole.WARMUP
        elif deciding[key] and fact in counted:
            deciding[key] -= 1
            role = SetRole.DECIDING
        elif fact not in hard:
            role = SetRole.LIGHT
        elif ranged and fact.reps < reps_low_of(session, config):
            role = SetRole.SHORT
        else:
            role = SetRole.COUNTED
        marked.append(MarkedSet(fact, role))
    return tuple(marked)


def _grows(
    history: tuple[Session, ...], sets: tuple[SetFact, ...], day: date, config: EngineConfig
) -> bool:
    return judge_progress((*history, Session(day, sets)), config).status == Status.GROWING


def _promised(history: tuple[Session, ...], goal: Goal, day: date, config: EngineConfig) -> bool:
    """True alone, after a lead-in and on top of the latest workout: never by its shape."""
    done = SetFact(Kind.WORK, goal.weight, goal.reps)
    lead_in = SetFact(Kind.WORK, goal.weight / 2, 12)
    workouts = ((done,), (lead_in, done), (*history[-1].sets, done))
    return all(_grows(history, sets, day, config) for sets in workouts)


def _goals(
    history: tuple[Session, ...], step: Decimal, day: date, config: EngineConfig
) -> tuple[Goal, ...]:
    # The heaviest weight of the latest workout, else of the one before it.
    weights = [max(f.weight for f in counted_sets(s)) for s in reversed(history[-2:])]
    step = observed_step(history, step)
    found: list[Goal] = []
    for weight in weights:
        for reps in range(1, _MOST_REPS + 1):
            if _promised(history, Goal(weight, reps), day, config):
                found.append(Goal(weight, reps))
                break
        if found:
            break
    # A heavier weight, with no more repetitions than the first way asks for.
    most = found[0].reps if found else _MOST_REPS
    base = found[0].weight if found else weights[0]
    for steps in range(1, _MOST_STEPS + 1):
        weight = base + step * steps
        for reps in range(config.heavy_reps[0], most + 1):
            if _promised(history, Goal(weight, reps), day, config):
                return (*found, Goal(weight, reps))
    return tuple(found)


def explain(
    history: tuple[Session, ...], step: Decimal, today: date, config: EngineConfig
) -> Explanation:
    """History is the one `judge_progress` takes; `step` is the weight step of the exercise."""
    done = tuple(s for s in history if counted_sets(s))
    progress = judge_progress(done, config)
    sessions = progress.sessions
    if not sessions:
        return Explanation(progress, (), None, None, (), False)
    split = split_at(sessions) if len(sessions) > 1 else len(sessions)
    earlier, later = sessions[:split], sessions[split:]
    old, new = comparison_pools(earlier, later, config)
    ranged = any(f.reps >= reps_low_of(s, config) for s in earlier for f in counted_sets(s))
    # Warm-ups are shown too: take the workouts as logged.
    logged = history[history.index(sessions[0]) :]
    compared = tuple(
        Compared(
            s.day,
            s.day >= later[0].day if later else False,
            reps_low_of(s, config),
            _mark(s, progress, ranged, config),
        )
        for s in logged
        if counted_sets(s)
    )
    day = max(today, sessions[-1].day + timedelta(days=1))
    # The weakest next workout there can be: if growth survives it, it survives any.
    weakest = SetFact(Kind.WORK, min(f.weight for s in sessions for f in counted_sets(s)), 1)
    already = _grows(done, (weakest,), day, config)
    return Explanation(
        progress,
        compared,
        best_estimate_of(old, config) if later else None,
        best_estimate_of(new, config) if later else None,
        () if already else _goals(done, step, day, config),
        already,
    )
