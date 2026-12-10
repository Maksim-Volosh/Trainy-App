"""Which day of the program comes next."""

from datetime import date

from app.domain.entities.program import DayEntity, ProgramEntity, Schedule
from app.domain.entities.workout import WorkoutEntity


def next_day(
    program: ProgramEntity, workouts: list[WorkoutEntity], today: date
) -> DayEntity | None:
    """workouts is oldest first."""
    if not program.days:
        return None
    if program.schedule == Schedule.WEEKDAYS:
        weekday = today.isoweekday()
        planned = [
            (min((d - weekday) % 7 for d in day.weekdays), index)
            for index, day in enumerate(program.days)
            if day.weekdays
        ]
        if planned:
            return program.days[min(planned)[1]]
    positions = {day.id: index for index, day in enumerate(program.days)}
    for workout in reversed(workouts):
        if workout.program_day_id in positions and not workout.is_active:
            index = positions[workout.program_day_id]
            return program.days[(index + 1) % len(program.days)]
    return program.days[0]
