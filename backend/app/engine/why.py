"""What a progress status rests on, and what would make it better."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.progress import Progress, Status, best_set, judge_progress, strength
from app.engine.sets import observed_step
from app.engine.types import Kind, Session, SetFact


class SetRole(StrEnum):
    BEST = "best"  # the best set of the workout: the only one that counts
    OTHER = "other"
    WARMUP = "warmup"
    SHORT = "short"  # a single or a double


@dataclass(frozen=True)
class MarkedSet:
    fact: SetFact
    role: SetRole


@dataclass(frozen=True)
class Compared:
    day: date
    latest: bool  # part of today's level
    sets: tuple[MarkedSet, ...]


@dataclass(frozen=True)
class Goal:
    """One set that, done in this many workouts in a row, changes the status."""

    weight: Decimal
    reps: int
    workouts: int
    becomes: Status


@dataclass(frozen=True)
class Explanation:
    progress: Progress
    compared: tuple[Compared, ...]  # oldest first
    goals: tuple[Goal, ...]  # more repetitions first, then more weight


# What counts as better than each status.
_BETTER = {
    Status.DECLINE: (Status.GROWING, Status.SLOW, Status.HOLDING, Status.PLATEAU),
    Status.PLATEAU: (Status.GROWING, Status.SLOW),
    Status.HOLDING: (Status.GROWING, Status.SLOW),
    Status.SLOW: (Status.GROWING,),
}


def _mark(session: Session, body: Decimal, config: EngineConfig) -> tuple[MarkedSet, ...]:
    best = best_set(session, body, config)
    marked = []
    for fact in session.sets:
        if fact.kind == Kind.WARMUP:
            role = SetRole.WARMUP
        elif fact is best:
            role = SetRole.BEST
        elif fact.reps < config.status_min_reps:
            role = SetRole.SHORT
        else:
            role = SetRole.OTHER
        marked.append(MarkedSet(fact, role))
    return tuple(marked)


def _compared(progress: Progress, body: Decimal, config: EngineConfig) -> tuple[Compared, ...]:
    """The workouts behind the level then and the level now."""
    size = config.level_workouts
    end = len(progress.sessions)
    latest = set(range(max(0, end - size), end))
    shown = set(latest)
    if progress.then is not None:
        at = next(i for i, p in enumerate(progress.points) if p.day == progress.then.day)
        shown |= set(range(max(0, at - size + 1), at + 1))
    return tuple(
        Compared(
            progress.sessions[i].day,
            i in latest,
            _mark(progress.sessions[i], body, config),
        )
        for i in sorted(shown)
    )


def _goals(
    history: tuple[Session, ...],
    progress: Progress,
    step: Decimal,
    today: date,
    config: EngineConfig,
    body: Decimal,
    since: date | None,
) -> tuple[Goal, ...]:
    better = _BETTER.get(progress.status)
    if better is None:
        return ()
    last = progress.sessions[-1]
    latest = best_set(last, body, config)
    assert latest is not None
    step = observed_step(history, step)
    # Nothing far above what was done lately is promised.
    ceiling = config.goal_reach * max(
        s
        for session in progress.sessions[-config.goal_lookback :]
        for f in session.sets
        if (s := strength(f, body, config)) is not None
    )
    first_day = max(today, last.day + timedelta(days=1))

    def status_after(done: SetFact, workouts: int) -> Status:
        extra = tuple(Session(first_day + timedelta(weeks=n), (done,)) for n in range(workouts))
        return judge_progress((*history, *extra), extra[-1].day, config, body, since).status

    for workouts in range(1, config.level_rank + 1):
        found: list[Goal] = []
        for weight in (latest.weight, latest.weight + step):
            most = found[0].reps - 1 if found else config.status_reps_cap
            for reps in range(config.goal_min_reps, most + 1):
                done = SetFact(Kind.WORK, weight, reps)
                score = strength(done, body, config)
                if score is None or score > ceiling:
                    break
                becomes = status_after(done, workouts)
                if becomes in better:
                    found.append(Goal(weight, reps, workouts, becomes))
                    break
        if found:
            return tuple(found)
    return ()


def explain(
    history: tuple[Session, ...],
    step: Decimal,
    today: date,
    config: EngineConfig,
    body: Decimal = Decimal(0),
    since: date | None = None,
) -> Explanation:
    """History is all of it, oldest first; `step` is the weight step of the exercise."""
    progress = judge_progress(history, today, config, body, since)
    if not progress.sessions:
        return Explanation(progress, (), ())
    return Explanation(
        progress,
        _compared(progress, body, config),
        _goals(history, progress, step, today, config, body, since),
    )
