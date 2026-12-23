"""Are there more repetitions at the same weight? A signal that only ever softens.

The status of an exercise is judged by its best set and stays as it is. Repetitions over all
the sets can say that a standstill or a dip is less than it looks (docs/progression_plan.md,
section 9).
"""

from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.progress import Status
from app.engine.sets import counted_sets
from app.engine.types import Session


class RepsDirection(StrEnum):
    UP = "up"
    FLAT = "flat"
    DOWN = "down"


@dataclass(frozen=True)
class TrendWorkout:
    day: date
    reps: tuple[int, ...]


@dataclass(frozen=True)
class RepsTrend:
    direction: RepsDirection
    weight: Decimal
    then: int  # repetitions of the compared sets earlier
    now: int  # and of late
    weeks: int  # between the first and the last compared workout
    workouts: tuple[TrendWorkout, ...]  # oldest first


def _days(history: tuple[Session, ...], pause: int) -> list[Session]:
    """One session a day, from the first one after the latest pause of the exercise."""
    days: dict[date, Session] = {}
    for session in history:
        known = days.get(session.day)
        sets = session.sets if known is None else known.sets + session.sets
        days[session.day] = Session(session.day, sets, session.imported)
    ordered = [days[day] for day in sorted(days) if counted_sets(days[day])]
    for index in range(len(ordered) - 1, 0, -1):
        if (ordered[index].day - ordered[index - 1].day).days >= pause:
            return ordered[index:]
    return ordered


def _main_weight(session: Session) -> Decimal:
    """The weight most sets were done with; of equals the heavier."""
    counts = Counter(s.weight for s in counted_sets(session))
    return max(counts, key=lambda weight: (counts[weight], weight))


def _sets_at(session: Session, weight: Decimal) -> int:
    return sum(1 for s in counted_sets(session) if s.weight == weight)


def _median(values: list[int]) -> Decimal:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return Decimal(ordered[middle])
    return Decimal(ordered[middle - 1] + ordered[middle]) / 2


def reps_trend(
    history: tuple[Session, ...], config: EngineConfig, minimum: int = 3
) -> RepsTrend | None:
    """History oldest first. None while there are too few workouts at the latest weight."""
    days = _days(history, config.status_pause_days)
    if not days:
        return None
    weight = _main_weight(days[-1])
    # One set of a workout at a weight says nothing about lasting: a ladder is left out.
    at_weight = [
        TrendWorkout(
            session.day,
            tuple(
                min(s.reps, config.status_reps_cap)
                for s in counted_sets(session)
                if s.weight == weight
            ),
        )
        for session in days
        if _main_weight(session) == weight and _sets_at(session, weight) >= 2
    ][-config.reps_trend_sessions :]
    if len(at_weight) < minimum:
        return None
    half = len(at_weight) // 2
    earlier, later = at_weight[:-half][-3:], at_weight[-half:]
    # Only the sets both have are compared: fewer of them is not a fall, more is not a gain.
    gains = [
        sum(b - a for a, b in zip(before.reps, after.reps, strict=False))
        for before in earlier
        for after in later
    ]
    gain = _median(gains)
    direction = (
        RepsDirection.UP
        if gain >= config.reps_trend_up
        else RepsDirection.DOWN
        if gain <= -config.reps_trend_down
        else RepsDirection.FLAT
    )
    compared = (*earlier, *later)
    sets = min(len(workout.reps) for workout in compared)
    then = int(_median([sum(workout.reps[:sets]) for workout in earlier]))
    return RepsTrend(
        direction,
        weight,
        then,
        then + int(gain.to_integral_value()),
        (compared[-1].day - compared[0].day).days // 7,
        compared,
    )


def shown_status(status: Status, trend: RepsTrend | None) -> Status:
    """What the user is told: never worse than the status, softer while the repetitions hold."""
    if trend is None:
        return status
    if status == Status.PLATEAU and trend.direction == RepsDirection.UP:
        return Status.HOLDING
    if status == Status.DECLINE and trend.direction != RepsDirection.DOWN:
        return Status.HOLDING
    return status


@dataclass(frozen=True)
class RepsWin:
    """A workout with more repetitions than the one before it at the same weight."""

    weight: Decimal
    then: int
    now: int


def reps_wins(history: tuple[Session, ...], config: EngineConfig) -> dict[date, RepsWin]:
    """By day. History oldest first; the earlier workout is not older than a familiar weight."""
    latest: dict[Decimal, TrendWorkout] = {}
    wins: dict[date, RepsWin] = {}
    for session in _days(history, pause=10_000):
        weight = _main_weight(session)
        reps = tuple(
            min(s.reps, config.status_reps_cap) for s in counted_sets(session) if s.weight == weight
        )
        if len(reps) < 2:
            continue
        before = latest.get(weight)
        if before is not None and (session.day - before.day).days <= config.familiar_days:
            sets = min(len(before.reps), len(reps))
            then, now = sum(before.reps[:sets]), sum(reps[:sets])
            if now > then:
                wins[session.day] = RepsWin(weight, then, now)
        latest[weight] = TrendWorkout(session.day, reps)
    return wins
