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


class Growth(StrEnum):
    """Which rule saw the growth."""

    REPS = "reps"  # more repetitions at the same weight
    ESTIMATE = "estimate"  # the estimated maximum
    WEIGHT = "weight"  # a heavier weight where there is no estimate
    HEAVY = "heavy"  # a clearly heavier weight in the heavy range


@dataclass(frozen=True)
class Evidence:
    """What of one side of the comparison the status was decided by."""

    day: date
    weight: Decimal
    reps: tuple[int, ...]  # of one weight, most first; one when the weights differ


@dataclass(frozen=True)
class Progress:
    status: Status
    sessions: tuple[Session, ...]  # the workouts the status was judged by, oldest first
    # The earlier workouts and the latest two; None while there is nothing to compare.
    before: Evidence | None = None
    after: Evidence | None = None
    grown_by: Growth | None = None


Comparison = tuple[Evidence, Evidence]


def reps_low_of(session: Session, config: EngineConfig) -> int:
    """The bottom of the usual range of this kind of workout."""
    if detect_scheme(session) == Scheme.PYRAMID:
        return config.heavy_reps[0]
    return min(config.compound_reps[0], config.isolation_reps[0])


Pool = list[tuple[SetFact, date]]


def _all_sets(sessions: tuple[Session, ...]) -> Pool:
    return [(f, s.day) for s in sessions for f in counted_sets(s)]


def _range_sets(sessions: tuple[Session, ...], config: EngineConfig) -> Pool:
    """The sets that reached the bottom of the range."""
    return [
        (f, s.day) for s in sessions for f in counted_sets(s) if f.reps >= reps_low_of(s, config)
    ]


def _best_set(pool: Pool, config: EngineConfig) -> Evidence:
    """By the estimated maximum, else by weight and repetitions."""
    _, weight, reps, day = max(
        (estimate_max(f, config) or Decimal(0), f.weight, f.reps, day) for f, day in pool
    )
    return Evidence(day, weight, (reps,))


def best_estimate_of(pool: Pool, config: EngineConfig) -> Decimal | None:
    estimates = (estimate_max(f, config) for f, _ in pool)
    return max((e for e in estimates if e is not None), default=None)


def _strength(weight: Decimal, reps: int) -> Decimal:
    """Epley without the limit on repetitions: to compare sets of one workout."""
    return weight * (1 + Decimal(reps) / 30)


def hard_sets(session: Session, config: EngineConfig) -> list[SetFact]:
    """The sets close to the best of the workout: lead-ins and warm-ups are left out."""
    done = counted_sets(session)
    top = max(_strength(f.weight, f.reps) for f in done)
    return [
        f for f in done if f.weight <= 0 or _strength(f.weight, f.reps) >= top * config.hard_share
    ]


def _most_reps(
    sessions: tuple[Session, ...], config: EngineConfig, *, in_range: bool = True
) -> dict[Decimal, Evidence]:
    """By weight: the best workout's hard sets, most repetitions first."""
    best: dict[Decimal, Evidence] = {}
    for session in sessions:
        low = reps_low_of(session, config) if in_range else 0
        by_weight: dict[Decimal, list[int]] = {}
        for fact in hard_sets(session, config):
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


def comparison_pools(
    earlier: tuple[Session, ...], later: tuple[Session, ...], config: EngineConfig
) -> tuple[Pool, Pool]:
    """The sets within the range of both sides.

    All of them for an exercise that was not done within it before. The later pool is empty
    when it fell out of the range: heavier sets short of it are no growth.
    """
    before = _range_sets(earlier, config)
    if before:
        return before, _range_sets(later, config)
    return _all_sets(earlier), _all_sets(later)


def _heavier(
    earlier: tuple[Session, ...], later: tuple[Session, ...], config: EngineConfig
) -> Comparison | None:
    """A clearly heavier weight within the heavy range that is no weaker by the estimate.

    Such a set is growth even when it is short of the usual range of the workout.
    """
    old, new = (
        [(f, day) for f, day in _all_sets(side) if f.weight > 0 and f.reps >= config.heavy_reps[0]]
        for side in (earlier, later)
    )
    best = best_estimate_of(old, config)
    if best is None:
        return None
    top, reps, day = max((f.weight, f.reps, day) for f, day in old)
    heavier = [
        (f, when)
        for f, when in new
        if f.weight >= top * (1 + config.plateau_growth)
        and (estimate_max(f, config) or Decimal(0)) >= best
    ]
    if not heavier:
        return None
    return Evidence(day, top, (reps,)), _best_set(heavier, config)


def _growth(
    earlier: tuple[Session, ...], later: tuple[Session, ...], config: EngineConfig
) -> tuple[Growth, Comparison] | None:
    """What shows that the latest workouts are better than the ones before them."""
    old, new = comparison_pools(earlier, later, config)
    before, now = best_estimate_of(old, config), best_estimate_of(new, config)
    # More repetitions at the same weight come first: the easiest change to see.
    done = _most_reps(earlier, config)
    # A light day with more repetitions is no growth: the set must be near the earlier best.
    floor = Decimal(0) if before is None else before * config.hard_share
    for weight, after in sorted(_most_reps(later, config).items(), reverse=True):
        if (
            weight in done
            and after.reps > done[weight].reps
            and (weight <= 0 or _strength(weight, after.reps[0]) >= floor)
        ):
            return Growth.REPS, _first_difference(done[weight], after)
    if before is not None and now is not None:
        if now >= before * (1 + config.plateau_growth):
            first, last = _best_set(old, config), _best_set(new, config)
            # A lighter weight with more repetitions does not read as getting stronger.
            if last.weight >= first.weight:
                return Growth.ESTIMATE, (first, last)
    elif before is None:
        # No estimate without a positive weight: assistance shrinking is growth too.
        def heaviest(sessions: tuple[Session, ...]) -> Decimal:
            return max(
                working_weight(s, detect_scheme(s), reps_low_of(s, config)) for s in sessions
            )

        if heaviest(later) > heaviest(earlier):
            before_set = _best_set(_all_sets(earlier), config)
            return Growth.WEIGHT, (before_set, _best_set(_all_sets(later), config))
    heavier = _heavier(earlier, later, config)
    return None if heavier is None else (Growth.HEAVY, heavier)


def _unchanged(
    earlier: tuple[Session, ...], later: tuple[Session, ...], config: EngineConfig
) -> Comparison:
    """Without growth: the repetitions at the heaviest weight both sides have."""
    for in_range in (True, False):
        before = _most_reps(earlier, config, in_range=in_range)
        after = _most_reps(later, config, in_range=in_range)
        if common := before.keys() & after.keys():
            return before[max(common)], after[max(common)]
    old, new = comparison_pools(earlier, later, config)
    return _best_set(old, config), _best_set(new or _all_sets(later), config)


def split_at(sessions: tuple[Session, ...]) -> int:
    """Where the latest workouts start: those before are what they are compared with."""
    return max(1, len(sessions) - 2)


def judge_progress(history: tuple[Session, ...], config: EngineConfig) -> Progress:
    """History is oldest first and cut by the caller at the latest break."""
    sessions = tuple(s for s in history if counted_sets(s))[-config.plateau_workouts :]
    if len(sessions) < 2:
        return Progress(Status.LOW_DATA, sessions)
    # The latest two workouts against the ones before them.
    split = split_at(sessions)
    earlier, later = sessions[:split], sessions[split:]
    grown = _growth(earlier, later, config)
    if grown is not None:
        rule, (before, after) = grown
        return Progress(Status.GROWING, sessions, before, after, rule)
    stuck = (
        len(sessions) >= config.plateau_workouts
        and (sessions[-1].day - sessions[0].day).days >= config.plateau_days
    )
    return Progress(
        Status.PLATEAU if stuck else Status.HOLDING,
        sessions,
        *_unchanged(earlier, later, config),
    )
