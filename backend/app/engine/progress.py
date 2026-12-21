"""Where an exercise is going: growing, creeping, standing still or going down.

The rules compare the typical result (the median of the best sets) of the latest workouts with
the same number of workouts before them, within the current run of the exercise (after its
latest pause). The number grows with the history, from 3 against 3 up to 6 against 6, and the
change that counts grows smaller with it: a few workouts are noisy, so only a big change is
told about. One good or bad day, lead-ins and heavy singles do not move a median.
"""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.engine.config import EngineConfig, WindowStep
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
    """The typical result at one workout and the set that stands for it."""

    day: date  # the workout the level is taken at (the latest one of its window)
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
    then: Point | None = None  # the typical result before the latest; None with too little data
    window: int = 0  # workouts in each of the two windows; 0 with too little data
    step: WindowStep | None = None  # the thresholds of that window
    settled: int = 0  # workouts after the pause that were left out as getting back into it
    run: int = 0  # workouts of the current run (after the latest pause) that count
    # The exercise's own latest pause: its last workout before it and the first one after.
    paused_on: date | None = None
    back_on: date | None = None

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


def _median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


@dataclass(frozen=True)
class _Scored:
    session: Session
    fact: SetFact
    score: Decimal

    @property
    def day(self) -> date:
        return self.session.day


def _scored(history: tuple[Session, ...], body: Decimal, config: EngineConfig) -> list[_Scored]:
    found = []
    for session in _by_day(history):
        fact = best_set(session, body, config)
        if fact is not None:
            score = strength(fact, body, config)
            assert score is not None
            found.append(_Scored(session, fact, score))
    return found


def _typical(window: list[_Scored], day: date) -> Point:
    """The median of the window, shown by the set that is closest to it."""
    level = _median([w.score for w in window])
    near = min(window, key=lambda w: (abs(w.score - level), -w.day.toordinal()))
    return Point(day, level, near.day, near.fact.weight, near.fact.reps)


def _run_start(scored: list[_Scored], config: EngineConfig) -> int:
    """The first workout after the latest pause of the exercise."""
    for index in range(len(scored) - 1, 0, -1):
        if (scored[index].day - scored[index - 1].day).days >= config.status_pause_days:
            return index
    return 0


def _step(run: list[_Scored], config: EngineConfig) -> WindowStep | None:
    """The largest step that has the workouts for it and fits the days."""
    for step in reversed(config.window_steps):
        if len(run) < 2 * step.size:
            continue
        if (run[-1].day - run[-2 * step.size].day).days <= config.window_days:
            return step
    return None


def _points(scored: list[_Scored], size: int, config: EngineConfig) -> list[Point]:
    """The typical result at every workout, over its last `size` ones of the same run."""
    points: list[Point] = []
    first = 0
    for index, item in enumerate(scored):
        if index and (item.day - scored[index - 1].day).days >= config.status_pause_days:
            first = index
        window = scored[max(first, index - size + 1) : index + 1]
        points.append(_typical(window, item.day))
    return points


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
    scored = _scored(history, body, config)
    sessions = tuple(item.session for item in scored)
    smallest = config.window_steps[0].size
    points = _points(scored, smallest, config)
    done = (tuple(points), sessions)

    def low(reason: LowData) -> Progress:
        return Progress(Status.LOW_DATA, *done, low_data=reason)

    if not scored:
        return low(LowData.FEW)
    begin = _run_start(scored, config)
    run = scored[begin:]
    if (today - scored[-1].day).days > config.status_stale_days:
        return replace(low(LowData.AWAY), run=len(run))
    paused = (scored[begin - 1].day, scored[begin].day) if begin else (None, None)
    step = _step(run, config)
    if step is None:
        reason = LowData.RETURNING if begin and len(run) < 2 * smallest else LowData.FEW
        return replace(low(reason), paused_on=paused[0], back_on=paused[1], run=len(run))

    size = step.size
    points = _points(scored, size, config)
    done = (tuple(points), sessions)
    old = points[-size - 1]
    level = points[-1].level
    # Growth has to beat the best typical result of the run before the latest group, not only
    # the group right before it: one bad stretch there would make a return to form look like growth.
    best = max(points[begin + size - 1 : len(points) - size], key=lambda p: (p.level, p.day))
    if level <= old.level * (1 - step.change):
        peak = max(points[begin:], key=lambda p: (p.level, p.day.toordinal()))
        return Progress(
            Status.DECLINE,
            *done,
            since=peak.day,
            then=old,
            window=size,
            step=step,
            paused_on=paused[0],
            back_on=paused[1],
        )
    gain = level / best.level - 1
    if gain >= step.change:
        return Progress(
            Status.GROWING,
            *done,
            then=best,
            window=size,
            step=step,
            paused_on=paused[0],
            back_on=paused[1],
        )
    if step.slow is not None and gain >= step.slow:
        return Progress(
            Status.SLOW,
            *done,
            then=best,
            window=size,
            step=step,
            paused_on=paused[0],
            back_on=paused[1],
        )
    # Standing still since the first workout as high as today's in the first window that is.
    index = next(
        i
        for i in range(begin + size - 1, len(points))
        if points[i].level >= level * config.stuck_share
    )
    window = scored[max(begin, index - size + 1) : index + 1]
    since = next(w.day for w in window if w.score >= level * config.stuck_share)
    days = config.stage_plateau_days if stage else config.plateau_days
    return Progress(
        Status.PLATEAU if (scored[-1].day - since).days >= days else Status.HOLDING,
        *done,
        since=since,
        then=best,
        window=size,
        step=step,
        paused_on=paused[0],
        back_on=paused[1],
    )
