from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

from app.domain.entities.exercise import ExerciseEntity, Muscle, WeightType
from app.domain.entities.workout import (
    LoggedSetEntity,
    SetType,
    SetValues,
    WorkoutEntity,
    WorkoutExerciseEntity,
    WorkoutSource,
)
from app.domain.services.muscle_trend import FETCHED, SHOWN, MuscleTrend, muscle_trends
from app.domain.services.muscle_volume import HALF

TODAY = date(2026, 12, 16)  # a Wednesday
MONDAY = TODAY - timedelta(days=TODAY.weekday())


def exercise(
    id: int,
    primary: Muscle,
    secondary: tuple[Muscle, ...] = (),
    kind: WeightType = WeightType.TOTAL,
) -> ExerciseEntity:
    found = MagicMock(spec=ExerciseEntity)
    found.id = id
    found.name = f"e{id}"
    found.primary_muscles = (primary,)
    found.secondary_muscles = secondary
    found.weight_type = kind
    return found


def workout(day: date, exercise_id: int, sets: list[tuple[str, int, SetType]]) -> WorkoutEntity:
    item = WorkoutExerciseEntity(
        id=1,
        exercise_id=exercise_id,
        plan=None,
        replaced_exercise_id=None,
        replace_reason=None,
        sets=tuple(
            LoggedSetEntity(i, SetValues(kind, Decimal(w), reps, None, None), None, None)
            for i, (w, reps, kind) in enumerate(sets)
        ),
    )
    found = MagicMock(spec=WorkoutEntity)
    found.performed_on = day
    found.source = WorkoutSource.PROGRAM
    found.exercises = (item,)
    return found


WORK = SetType.WORK


def of(trends: list[MuscleTrend], muscle: Muscle) -> MuscleTrend:
    return next(t for t in trends if t.muscle == muscle)


def test_sets_and_load_by_week_with_secondary_halves() -> None:
    bench = exercise(1, Muscle.CHEST, (Muscle.TRICEPS,))
    done = [
        workout(MONDAY, 1, [("60", 10, WORK), ("60", 10, WORK), ("20", 10, SetType.WARMUP)]),
        workout(MONDAY - timedelta(weeks=1), 1, [("50", 10, WORK)]),
    ]
    trends = muscle_trends(done, {1: bench}, TODAY, HALF)
    chest = of(trends, Muscle.CHEST)
    assert len(chest.sets) == SHOWN
    assert chest.sets[-1] == 2 and chest.sets[-2] == 1  # the warm-up is not counted
    assert chest.load[-1] == 1200 and chest.load[-2] == 500
    triceps = of(trends, Muscle.TRICEPS)
    assert triceps.sets[-1] == 1 and triceps.load[-1] == 600
    assert chest.top == [(1, Decimal(3))]


def test_a_dumbbell_counts_twice_and_assistance_has_no_load() -> None:
    dumbbell = exercise(1, Muscle.CHEST, kind=WeightType.PER_DUMBBELL)
    helped = exercise(2, Muscle.LATS, kind=WeightType.ASSISTED)
    done = [workout(MONDAY, 1, [("20", 10, WORK)]), workout(MONDAY, 2, [("30", 10, WORK)])]
    trends = muscle_trends(done, {1: dumbbell, 2: helped}, TODAY, HALF)
    assert of(trends, Muscle.CHEST).load[-1] == 400
    assert of(trends, Muscle.LATS).sets[-1] == 1 and of(trends, Muscle.LATS).load[-1] == 0


def test_change_compares_four_whole_weeks_with_the_four_before() -> None:
    squat = exercise(1, Muscle.QUADRICEPS)
    done = [workout(MONDAY - timedelta(weeks=n), 1, [("100", 5, WORK)] * 3) for n in range(1, 5)]
    done += [workout(MONDAY - timedelta(weeks=n), 1, [("100", 5, WORK)] * 2) for n in range(5, 9)]
    quads = of(muscle_trends(done, {1: squat}, TODAY, HALF), Muscle.QUADRICEPS)
    assert quads.sets_change == 50 and quads.load_change == 50
    assert FETCHED == SHOWN + 1


def test_no_change_without_earlier_weeks() -> None:
    squat = exercise(1, Muscle.QUADRICEPS)
    quads = of(
        muscle_trends([workout(MONDAY, 1, [("100", 5, WORK)])], {1: squat}, TODAY, HALF),
        Muscle.QUADRICEPS,
    )
    assert quads.sets_change is None


def test_old_workouts_and_unknown_exercises_are_ignored() -> None:
    squat = exercise(1, Muscle.QUADRICEPS)
    done = [
        workout(MONDAY - timedelta(weeks=20), 1, [("100", 5, WORK)]),
        workout(MONDAY, 9, [("1", 1, WORK)]),
    ]
    assert all(sum(t.sets) == 0 for t in muscle_trends(done, {1: squat}, TODAY, HALF))


def test_a_helping_muscle_can_stay_out_of_the_count() -> None:
    bench = exercise(1, Muscle.CHEST, (Muscle.TRICEPS,))
    done = [workout(MONDAY, 1, [("60", 10, WORK), ("60", 10, WORK)])]
    trends = muscle_trends(done, {1: bench}, TODAY, Decimal(0))
    assert of(trends, Muscle.CHEST).sets[-1] == 2
    triceps = of(trends, Muscle.TRICEPS)
    assert triceps.sets[-1] == 0 and triceps.load[-1] == 0 and triceps.top == []
