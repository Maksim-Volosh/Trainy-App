"""Which day of the program comes next."""

from datetime import date, timedelta

from app.domain.entities.plan import PlanChangeEntity
from app.domain.entities.program import DayEntity, ProgramEntity, Schedule
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.schedule import planned_workouts


def next_day(
    program: ProgramEntity,
    workouts: list[WorkoutEntity],
    today: date,
    changes: list[PlanChangeEntity],
) -> DayEntity | None:
    """workouts is oldest first."""
    if not program.days:
        return None
    # A workout moved to today counts in any program.
    for planned in planned_workouts(program, changes, today, today + timedelta(days=13)):
        if program.schedule == Schedule.WEEKDAYS or planned.on == today:
            return next(day for day in program.days if day.id == planned.day_id)
    positions = {day.id: index for index, day in enumerate(program.days)}
    for workout in reversed(workouts):
        if workout.program_day_id in positions and not workout.is_active:
            index = positions[workout.program_day_id]
            return program.days[(index + 1) % len(program.days)]
    return program.days[0]
