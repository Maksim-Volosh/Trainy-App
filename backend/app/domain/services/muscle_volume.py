"""Sets per muscle over the last seven days."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.workout import SetType, WorkoutEntity

DAYS = 7


@dataclass(frozen=True)
class MuscleVolume:
    muscle: Muscle
    sets: Decimal  # a secondary muscle counts a set as a half
    exercises: dict[int, Decimal]  # where they came from, by exercise ID


def weekly_volume(
    workouts: list[WorkoutEntity], exercises: dict[int, ExerciseEntity], today: date
) -> list[MuscleVolume]:
    """Every muscle, in the fixed order; warm-ups do not count."""
    first = today - timedelta(days=DAYS - 1)
    totals: dict[Muscle, dict[int, Decimal]] = {muscle: {} for muscle in Muscle}
    for workout in workouts:
        if not first <= workout.performed_on <= today:
            continue
        for item in workout.exercises:
            exercise = exercises.get(item.exercise_id)
            sets = sum(1 for s in item.sets if s.values.type != SetType.WARMUP)
            if exercise is None or not sets:
                continue
            shares = {m: Decimal("0.5") for m in exercise.secondary_muscles}
            shares |= {m: Decimal(1) for m in exercise.primary_muscles}
            for muscle, share in shares.items():
                own = totals[muscle]
                own[exercise.id] = own.get(exercise.id, Decimal(0)) + share * sets
    return [
        MuscleVolume(muscle, sum(own.values(), Decimal(0)), own) for muscle, own in totals.items()
    ]
