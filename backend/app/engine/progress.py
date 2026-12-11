"""Where an exercise is going: growing, creeping, standing still or going down.

The rules are about the level: the second strongest of the best sets of the last four
workouts, so one good or bad day, lead-ins and heavy singles do not move it. All of the history
is read.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig
from app.engine.types import Kind, Session, SetFact


class Status(StrEnum):
    GROWING = "growing"
    SLOW = "slow"
    HOLDING = "holding"
    PLATEAU = "plateau"
    DECLINE = "decline"
    LOW_DATA = "low_data"


class LowData(StrEnum):
    FEW = "few"  # too few workouts or too short a history
    RETURNING = "returning"  # back from a pause not long enough ago
    AWAY = "away"  # not done lately


@dataclass(frozen=True)
class Point:
    """The level at one workout and the set that stands for it."""

    day: date  # the workout the level is taken at
    level: Decimal
    set_day: date
    weight: Decimal
    reps: int


@dataclass(frozen=True)
class Progress:
    status: Status
    points: tuple[Point, ...]  # the level at every workout, oldest first
    sessions: tuple[Session, ...]  # the same workouts
    since: date | None = None  # when the peak was or the standing still began
    low_data: LowData | None = None
    then: Point | None = None  # what today's level is compared with; None with too little data
    needed: Decimal | None = None  # the level that would make the status better
    settled: int = 0  # workouts after the pause that were left out as getting back into it

    @property
    def now(self) -> Point | None:
        return self.points[-1] if self.points else None


def strength(fact: SetFact, body: Decimal, config: EngineConfig) -> Decimal | None:
    """Epley with the repetitions capped; None for warm-ups, singles and doubles."""
    weight = fact.weight + body
    if fact.kind == Kind.WARMUP or fact.reps < config.status_min_reps or weight <= 0:
        return None
    return weight * (1 + Decimal(min(fact.reps, config.status_reps_cap)) / 30)


def best_set(session: Session, body: Decimal, config: EngineConfig) -> SetFact | None:
    scored = [(s, f) for f in session.sets if (s := strength(f, body, config)) is not None]
    return max(scored, key=lambda pair: pair[0])[1] if scored else None


def _by_day(history: tuple[Session, ...]) -> list[Session]:
    days: dict[date, Session] = {}
    for session in history:
        known = days.get(session.day)
        sets = session.sets if known is None else known.sets + session.sets
        days[session.day] = Session(session.day, sets, session.imported)
    return [days[day] for day in sorted(days)]


def _points(
    history: tuple[Session, ...], body: Decimal, config: EngineConfig
) -> tuple[list[Session], list[Point]]:
    sessions: list[Session] = []
    best: list[tuple[Decimal, date, SetFact]] = []
    points: list[Point] = []
    for session in _by_day(history):
        fact = best_set(session, body, config)
        if fact is None:
            continue
        score = strength(fact, body, config)
        assert score is not None
        sessions.append(session)
        best.append((score, session.day, fact))
        window = sorted(best[-config.level_workouts :], key=lambda b: (b[0], b[1]), reverse=True)
        level, set_day, shown = window[min(config.level_rank, len(window)) - 1]
        points.append(Point(session.day, level, set_day, shown.weight, shown.reps))
    return sessions, points


def _peak(points: list[Point], until: date) -> Point | None:
    """The highest level up to that day, the earliest of equal ones."""
    return max((p for p in points if p.day <= until), key=lambda p: p.level, default=None)


def _settling_in(history: tuple[Session, ...], body: Decimal, config: EngineConfig) -> int:
    """How many of the first workouts of the stage were far below the ones after them."""
    scores = [
        score
        for session in history
        if (fact := best_set(session, body, config)) is not None
        and (score := strength(fact, body, config)) is not None
    ]
    skipped = 0
    for index in range(min(config.settle_workouts, len(scores) - config.settle_look)):
        later = max(scores[index + 1 : index + 1 + config.settle_look])
        if scores[index] >= later * config.settle_share:
            break
        skipped += 1
    return skipped


def judge_progress(
    history: tuple[Session, ...],
    today: date,
    config: EngineConfig,
    body: Decimal = Decimal(0),
    since: date | None = None,
) -> Progress:
    """History is all of it, oldest first. `body` is added to the weight of each set.

    With `since`, only the stage from that day is judged, over horizons that fit it.
    """
    if since is None:
        return _judge(history, today, config, body, stage=False)
    history = tuple(s for s in history if s.day >= since)
    days = _by_day(history)
    settled = _settling_in(tuple(days), body, config)
    if settled:
        counted = [s for s in days if best_set(s, body, config) is not None]
        history = tuple(s for s in history if s.day >= counted[settled].day)
    return replace(_judge(history, today, config, body, stage=True), settled=settled)


def _judge(
    history: tuple[Session, ...],
    today: date,
    config: EngineConfig,
    body: Decimal,
    *,
    stage: bool,
) -> Progress:
    sessions, points = _points(history, body, config)
    done = (tuple(points), tuple(sessions))

    def low(reason: LowData) -> Progress:
        return Progress(Status.LOW_DATA, *done, low_data=reason)

    if not points:
        return low(LowData.FEW)
    last = points[-1].day
    if (today - last).days > config.status_stale_days:
        return low(LowData.AWAY)
    recent = sum(p.day > last - timedelta(days=config.growth_days) for p in points)
    span = (last - points[0].day).days
    horizon = min(config.growth_days, span // 2) if stage else config.growth_days
    decline_days = config.stage_decline_days if stage else config.decline_days
    plateau_days = config.stage_plateau_days if stage else config.plateau_days
    old = _peak(points, last - timedelta(days=horizon))
    if len(points) < config.status_min_workouts or recent < config.status_recent_workouts:
        return low(LowData.FEW)
    if old is None or (stage and span < config.stage_min_days):
        return low(LowData.FEW)
    for index in range(len(points) - 1, 0, -1):
        back = points[index].day
        if (back - points[index - 1].day).days >= config.status_pause_days:
            after = len(points) - index
            if after < config.back_workouts or (last - back).days < config.back_days:
                return low(LowData.RETURNING)
            break

    level = points[-1].level
    peak = _peak(points, last)
    assert peak is not None
    if level <= peak.level * config.decline_share and (last - peak.day).days >= decline_days:
        floor = peak.level * config.decline_share
        return Progress(Status.DECLINE, *done, since=peak.day, then=peak, needed=floor)
    growth = old.level * (1 + config.growth_share)
    if level >= growth:
        return Progress(Status.GROWING, *done, then=old)
    older = _peak(points, last - timedelta(days=config.slow_days))
    slow = None
    if older is not None:
        slow = max(older.level * (1 + config.slow_share), old.level * config.slow_floor)
    elif stage:
        older, slow = old, old.level * (1 + config.stage_slow_share)
    if older is not None and slow is not None and level >= slow:
        return Progress(Status.SLOW, *done, then=older, needed=growth)
    start = next(p for p in points if p.level >= level * config.stuck_share)
    return Progress(
        Status.PLATEAU if (last - start.day).days >= plateau_days else Status.HOLDING,
        *done,
        since=start.day,
        then=start,
        needed=growth if slow is None else min(slow, growth),
    )
