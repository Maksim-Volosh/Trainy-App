"""Sets per muscle this week (from Monday), and what the program plans for a week."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity, Muscle, RecordType
from app.domain.entities.program import ProgramEntity, Schedule
from app.domain.entities.workout import (
    SetType,
    SetValues,
    WorkoutEntity,
    WorkoutExerciseEntity,
    WorkoutSource,
)
from app.engine.config import IMPORT_WARMUP_SHARE

HALF = Decimal("0.5")


def shares(exercise: ExerciseEntity, secondary: Decimal = HALF) -> dict[Muscle, Decimal]:
    """How much of a set goes to each muscle; `secondary` is the share of a helping muscle.

    A run or a bike trains no muscle in the sense of the counter and the analysis of a program.
    """
    if exercise.record_type == RecordType.CARDIO:
        return {}
    shares = {m: secondary for m in exercise.secondary_muscles} if secondary > 0 else {}
    return shares | {m: Decimal(1) for m in exercise.primary_muscles}


@dataclass(frozen=True)
class MuscleVolume:
    muscle: Muscle
    sets: Decimal  # a secondary muscle counts a set as a half
    exercises: dict[int, Decimal]  # where they came from, by exercise ID


def counted_sets(workout: WorkoutEntity, item: WorkoutExerciseEntity) -> list[SetValues]:
    """Sets that count for the muscles: no warm-ups, also the unmarked ones of an import."""
    sets = [s.values for s in item.sets if s.values.type != SetType.WARMUP]
    weights = [s.weight for s in sets]
    if workout.source == WorkoutSource.IMPORT and weights and max(weights) > 0:
        light = max(weights) * IMPORT_WARMUP_SHARE
        return [s for s in sets if s.weight >= light]
    return sets


def set_count(workout: WorkoutEntity, item: WorkoutExerciseEntity) -> int:
    return len(counted_sets(workout, item))


def weekly_volume(
    workouts: list[WorkoutEntity],
    exercises: dict[int, ExerciseEntity],
    today: date,
    secondary: Decimal,
) -> list[MuscleVolume]:
    """Every muscle, in the fixed order; warm-ups do not count."""
    first = today - timedelta(days=today.weekday())
    totals: dict[Muscle, dict[int, Decimal]] = {muscle: {} for muscle in Muscle}
    for workout in workouts:
        if not first <= workout.performed_on <= today:
            continue
        for item in workout.exercises:
            exercise = exercises.get(item.exercise_id)
            sets = set_count(workout, item)
            if exercise is None or not sets or exercise.record_type == RecordType.CARDIO:
                continue
            for muscle, share in shares(exercise, secondary).items():
                own = totals[muscle]
                own[exercise.id] = own.get(exercise.id, Decimal(0)) + share * sets
    return [
        MuscleVolume(muscle, sum(own.values(), Decimal(0)), own) for muscle, own in totals.items()
    ]


def planned_volume(
    program: ProgramEntity,
    exercises: dict[int, ExerciseEntity],
    days_per_week: int | None,
    secondary: Decimal,
) -> dict[Muscle, Decimal]:
    """Sets per muscle the program gives in a week.

    Days tied to weekdays come that many times; days in turn share the workouts of a week,
    as many as the user said they train, otherwise one turn of the program a week.
    """
    if not program.days:
        return {}
    per_turn = Decimal(days_per_week or len(program.days)) / len(program.days)
    totals: dict[Muscle, Decimal] = {}
    for day in program.days:
        times = Decimal(len(day.weekdays)) if program.schedule == Schedule.WEEKDAYS else per_turn
        for row in day.exercises:
            exercise = exercises.get(row.plan.exercise_id)
            if exercise is None:
                continue
            for muscle, share in shares(exercise, secondary).items():
                totals[muscle] = totals.get(muscle, Decimal(0)) + share * row.plan.sets * times
    return totals
