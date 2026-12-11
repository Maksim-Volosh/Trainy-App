"""Where an exercise is going: growing, holding or stuck."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.records import estimate_max
from app.engine.sets import counted_sets, detect_scheme, working_weight
from app.engine.types import Scheme, Session, SetFact


class Status(StrEnum):
    GROWING = "growing"
    HOLDING = "holding"
    PLATEAU = "plateau"
    LOW_DATA = "low_data"


@dataclass(frozen=True)
class Evidence:
    """What of one side of the comparison the status was decided by."""

    day: date
    weight: Decimal
    reps: tuple[int, ...]  # one set; more when growth shows in a further set


@dataclass(frozen=True)
class Progress:
    status: Status
    sessions: tuple[Session, ...]  # the workouts the status was judged by, oldest first
    # The earlier workouts and the latest two; None while there is nothing to compare.
    before: Evidence | None = None
    after: Evidence | None = None


Comparison = tuple[Evidence, Evidence]


def _reps_low(session: Session, config: EngineConfig) -> int:
    """The bottom of the usual range of this kind of workout."""
    if detect_scheme(session) == Scheme.PYRAMID:
        return config.heavy_reps[0]
    return min(config.compound_reps[0], config.isolation_reps[0])


def _estimate(fact: SetFact, config: EngineConfig) -> Decimal:
    return estimate_max(fact, config) or Decimal(0)


def _best_set(sessions: tuple[Session, ...], config: EngineConfig) -> Evidence:
    """By the estimated maximum, else by weight and repetitions."""
    _, weight, reps, day = max(
        (_estimate(f, config), f.weight, f.reps, s.day) for s in sessions for f in counted_sets(s)
    )
    return Evidence(day, weight, (reps,))


def _best_estimate(sessions: tuple[Session, ...], config: EngineConfig) -> Decimal | None:
    estimates = (estimate_max(f, config) for s in sessions for f in counted_sets(s))
    return max((e for e in estimates if e is not None), default=None)


def _strength(weight: Decimal, reps: int) -> Decimal:
    """Epley without the limit on repetitions: to compare sets of one workout."""
    return weight * (1 + Decimal(reps) / 30)


def _hard_sets(session: Session, config: EngineConfig) -> list[SetFact]:
    """The sets close to the best of the workout: lead-ins and warm-ups are left out."""
    done = counted_sets(session)
    top = max(_strength(f.weight, f.reps) for f in done)
    return [
        f for f in done if f.weight <= 0 or _strength(f.weight, f.reps) >= top * config.hard_share
    ]


def _most_reps(sessions: tuple[Session, ...], config: EngineConfig) -> dict[Decimal, Evidence]:
    """By weight: the best workout's hard sets within the range, most repetitions first."""
    best: dict[Decimal, Evidence] = {}
    for session in sessions:
        low = _reps_low(session, config)
        by_weight: dict[Decimal, list[int]] = {}
        for fact in _hard_sets(session, config):
            if fact.reps >= low:
                by_weight.setdefault(fact.weight, []).append(fact.reps)
        for weight, reps in by_weight.items():
            done = Evidence(session.day, weight, tuple(sorted(reps, reverse=True)))
            if weight not in best or done.reps > best[weight].reps:
                best[weight] = done
    return best


def _first_difference(before: Evidence, after: Evidence) -> Comparison:
    """Both cut after the set that made the difference."""
    pairs = zip(before.reps, after.reps, strict=False)
    index = next((i for i, (a, b) in enumerate(pairs) if a != b), len(before.reps))
    return (
        Evidence(before.day, before.weight, before.reps[: index + 1]),
        Evidence(after.day, after.weight, after.reps[: index + 1]),
    )


def _growth(
    earlier: tuple[Session, ...], later: tuple[Session, ...], config: EngineConfig
) -> Comparison | None:
    """What shows that the latest workouts are better than the ones before them."""
    before, now = _best_estimate(earlier, config), _best_estimate(later, config)
    if before is not None and now is not None:
        if now >= before * (1 + config.plateau_growth):
            return _best_set(earlier, config), _best_set(later, config)
    elif before is None:
        # No estimate without a positive weight: assistance shrinking is growth too.
        def heaviest(sessions: tuple[Session, ...]) -> Decimal:
            return max(working_weight(s, detect_scheme(s), _reps_low(s, config)) for s in sessions)

        if heaviest(later) > heaviest(earlier):
            return _best_set(earlier, config), _best_set(later, config)
    done = _most_reps(earlier, config)
    # A light day with more repetitions is no growth: the set must be near the earlier best.
    floor = Decimal(0) if before is None else before * config.hard_share
    for weight, after in sorted(_most_reps(later, config).items(), reverse=True):
        if (
            weight in done
            and after.reps > done[weight].reps
            and (weight <= 0 or _strength(weight, after.reps[0]) >= floor)
        ):
            return _first_difference(done[weight], after)
    return None


def judge_progress(history: tuple[Session, ...], config: EngineConfig) -> Progress:
    """History is oldest first and cut by the caller at the latest break."""
    sessions = tuple(s for s in history if counted_sets(s))[-config.plateau_workouts :]
    if len(sessions) < 2:
        return Progress(Status.LOW_DATA, sessions)
    # The latest two workouts against the ones before them.
    split = max(1, len(sessions) - 2)
    earlier, later = sessions[:split], sessions[split:]
    grown = _growth(earlier, later, config)
    if grown is not None:
        return Progress(Status.GROWING, sessions, *grown)
    stuck = (
        len(sessions) >= config.plateau_workouts
        and (sessions[-1].day - sessions[0].day).days >= config.plateau_days
    )
    return Progress(
        Status.PLATEAU if stuck else Status.HOLDING,
        sessions,
        _best_set(earlier, config),
        _best_set(later, config),
    )
