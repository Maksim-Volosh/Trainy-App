"""How long the user's workouts really take, compared with the estimate."""

from collections.abc import Callable

from app.domain.entities.exercise import ExerciseEntity, RecordType
from app.domain.entities.workout import SetType, WorkoutEntity
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_seconds, time_factor


def personal_factor(
    workouts: list[WorkoutEntity],
    exercises: dict[int, ExerciseEntity],
    rest: Callable[[int | None, bool], int],
    config: EngineConfig,
) -> float:
    """rest gives the seconds for the chosen rest of an exercise and whether it is compound."""
    ratios = []
    for workout in workouts:
        done = [s.done_at for e in workout.exercises for s in e.sets if s.done_at]
        if workout.started_at is None or workout.finished_at is None or not done:
            continue
        # A run or a bike is not a number of sets: such a workout says nothing of the pace.
        if any(
            exercises[e.exercise_id].record_type == RecordType.CARDIO
            for e in workout.exercises
            if e.sets
        ):
            continue
        items = []
        for position, item in enumerate(e for e in workout.exercises if e.sets):
            exercise = exercises[item.exercise_id]
            warmups = sum(s.values.type == SetType.WARMUP for s in item.sets)
            items.append(
                DayItem(
                    position,
                    len(item.sets) - warmups,
                    rest(item.plan.rest_seconds if item.plan else None, exercise.is_compound),
                    warmups,
                    exercise.is_compound,
                    None,
                    (),
                    (),
                    item.superset_group,
                )
            )
        # To the last set: the workout may have been closed hours later by itself.
        spent = (max(done) - workout.started_at).total_seconds()
        ratios.append(spent / estimate_seconds(items, config))
    return time_factor(ratios, config)
