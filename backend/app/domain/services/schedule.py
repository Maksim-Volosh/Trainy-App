"""Dates of planned workouts, for programs tied to days of the week."""

from datetime import date, timedelta
from itertools import pairwise
from statistics import median

from app.domain.entities.plan import PlanChangeEntity, PlannedWorkoutEntity
from app.domain.entities.program import ProgramEntity, Schedule
from app.domain.entities.workout import WorkoutEntity
from app.engine.config import EngineConfig

# A miss older than this is not asked about any more.
_MISSED_DAYS = 14

# The weekdays (1 is Monday) of a program of so many days a week, spread over the week.
_USUAL_WEEKDAYS = {
    1: (1,),
    2: (1, 4),
    3: (1, 3, 5),
    4: (1, 2, 4, 5),
    5: (1, 2, 3, 4, 5),
    6: (1, 2, 3, 4, 5, 6),
    7: (1, 2, 3, 4, 5, 6, 7),
}


def usual_weekdays(days: int) -> tuple[int, ...]:
    """Where the days of a program fall in the week when the user has not chosen yet."""
    return _USUAL_WEEKDAYS[min(7, max(1, days))]


def planned_workouts(
    program: ProgramEntity, changes: list[PlanChangeEntity], start: date, end: date
) -> list[PlannedWorkoutEntity]:
    """Planned workouts from start to end, both included, by date."""
    names = {day.id: day.name for day in program.days}
    changed = {(c.day_id, c.original_date) for c in changes}
    result = [
        PlannedWorkoutEntity(c.moved_to, c.day_id, names[c.day_id], c.original_date)
        for c in changes
        if c.day_id in names and c.moved_to is not None and start <= c.moved_to <= end
    ]
    if program.schedule == Schedule.WEEKDAYS:
        for offset in range((end - start).days + 1):
            day_date = start + timedelta(days=offset)
            result += [
                PlannedWorkoutEntity(day_date, day.id, day.name, day_date)
                for day in program.days
                if day_date.isoweekday() in day.weekdays and (day.id, day_date) not in changed
            ]
    return sorted(result, key=lambda p: (p.on, p.day_id))


def missed_workout(
    program: ProgramEntity,
    changes: list[PlanChangeEntity],
    workouts: list[WorkoutEntity],
    today: date,
) -> PlannedWorkoutEntity | None:
    """The latest planned workout that passed without being done, moved or skipped."""
    start = max(program.created_on, today - timedelta(days=_MISSED_DAYS))
    passed = planned_workouts(program, changes, start, today - timedelta(days=1))
    if not passed:
        return None
    latest = passed[-1]
    # Once a later one was moved or skipped, older misses are history.
    if any(c.original_date > latest.original_date for c in changes):
        return None
    done = any(
        w.performed_on == latest.on
        or (w.program_day_id == latest.day_id and w.performed_on > latest.on)
        for w in workouts
    )
    return None if done else latest


def long_pause(days: list[date], today: date, config: EngineConfig) -> bool:
    """Whether the user has been away clearly longer than is usual for them.

    days are the days they trained on, oldest first.
    """
    if not days:
        return False
    away = (today - days[-1]).days
    if away < config.pause_days:
        return False
    gaps = [(later - earlier).days for earlier, later in pairwise(days)][-config.pause_gaps :]
    return len(gaps) < config.pause_min_gaps or away >= median(gaps) * float(config.pause_ratio)
