"""Sets and load (kg) per muscle for each of the last weeks, and how they changed."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity, Muscle, RecordType, WeightType
from app.domain.entities.workout import WorkoutEntity
from app.domain.services.muscle_volume import counted_sets, shares

# Eight weeks are shown, the current one included; one more week before them
# is only for the comparison: four whole weeks against the four before.
SHOWN = 8
FETCHED = SHOWN + 1
COMPARED = 4
TOP = 3


@dataclass(frozen=True)
class MuscleTrend:
    muscle: Muscle
    sets: list[Decimal]  # a secondary muscle counts a set as a half; oldest week first
    load: list[Decimal]  # kg lifted, the same shares
    sets_change: Decimal | None  # percent, last four whole weeks against the four before
    load_change: Decimal | None  # None where there was nothing before
    top: list[tuple[int, Decimal]]  # exercise ID and sets over the shown weeks


def _kilos(exercise: ExerciseEntity, weight: Decimal, reps: int) -> Decimal:
    """Load of a set: a dumbbell is counted twice; with help the body weight is unknown."""
    if exercise.weight_type == WeightType.ASSISTED:
        return Decimal(0)
    pair = 2 if exercise.weight_type == WeightType.PER_DUMBBELL else 1
    return weight * reps * pair


def _change(series: list[Decimal]) -> Decimal | None:
    """Percent between the four weeks before the current one and the four before those."""
    recent = sum(series[-1 - COMPARED : -1], Decimal(0))
    before = sum(series[-1 - 2 * COMPARED : -1 - COMPARED], Decimal(0))
    if before == 0:
        return None
    return (recent - before) / before * 100


def week_starts(today: date) -> list[date]:
    first = today - timedelta(days=today.weekday(), weeks=FETCHED - 1)
    return [first + timedelta(weeks=n) for n in range(FETCHED)]


def muscle_trends(
    workouts: list[WorkoutEntity],
    exercises: dict[int, ExerciseEntity],
    today: date,
    secondary: Decimal,
) -> list[MuscleTrend]:
    starts = week_starts(today)
    sets = {m: [Decimal(0)] * FETCHED for m in Muscle}
    load = {m: [Decimal(0)] * FETCHED for m in Muscle}
    by_exercise: dict[Muscle, dict[int, Decimal]] = {m: {} for m in Muscle}
    for workout in workouts:
        if not starts[0] <= workout.performed_on <= today:
            continue
        week = (workout.performed_on - starts[0]).days // 7
        for item in workout.exercises:
            exercise = exercises.get(item.exercise_id)
            done = counted_sets(workout, item)
            if exercise is None or not done or exercise.record_type == RecordType.CARDIO:
                continue
            kilos = sum((_kilos(exercise, s.weight, s.reps) for s in done), Decimal(0))
            for muscle, share in shares(exercise, secondary).items():
                sets[muscle][week] += share * len(done)
                load[muscle][week] += share * kilos
                if week > 0:
                    own = by_exercise[muscle]
                    own[exercise.id] = own.get(exercise.id, Decimal(0)) + share * len(done)
    return [
        MuscleTrend(
            muscle=m,
            sets=sets[m][1:],
            load=load[m][1:],
            sets_change=_change(sets[m]),
            load_change=_change(load[m]),
            top=sorted(by_exercise[m].items(), key=lambda kv: -kv[1])[:TOP],
        )
        for m in Muscle
    ]
