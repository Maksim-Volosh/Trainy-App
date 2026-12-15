from datetime import date, timedelta

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.workout import SetType, WorkoutEntity
from app.domain.services.training_style import Style, detect_style
from tests.unit.test_muscle_trend import exercise, workout

LAST = date(2026, 12, 16)
SETS = [("60", 8, SetType.WORK)] * 3

LIBRARY: dict[int, ExerciseEntity] = {
    1: exercise(1, Muscle.CHEST),
    2: exercise(2, Muscle.FRONT_DELT, (Muscle.TRICEPS,)),
    3: exercise(3, Muscle.TRICEPS),
    4: exercise(4, Muscle.LATS),
    5: exercise(5, Muscle.BICEPS),
    6: exercise(6, Muscle.REAR_DELT),
    7: exercise(7, Muscle.QUADRICEPS),
    8: exercise(8, Muscle.HAMSTRINGS),
    9: exercise(9, Muscle.SIDE_DELT),
}
PUSH, PULL, LEGS = (1, 2, 3), (4, 5, 6), (7, 8)


def day(offset: int, ids: tuple[int, ...]) -> WorkoutEntity:
    done = workout(LAST - timedelta(days=offset), ids[0], SETS)
    done.exercises = tuple(  # type: ignore[misc]
        item for i in ids for item in workout(LAST, i, SETS).exercises
    )
    return done


def cycle(*kinds: tuple[int, ...], rounds: int = 3) -> list[WorkoutEntity]:
    return [day(2 * n, kinds[n % len(kinds)]) for n in range(rounds * len(kinds))]


def test_every_day_hits_both_halves_is_full_body() -> None:
    assert detect_style(cycle((1, 4, 7), rounds=8), LIBRARY) == Style.FULL_BODY


def test_push_pull_legs_days() -> None:
    assert detect_style(cycle(PUSH, PULL, LEGS), LIBRARY) == Style.PPL


def test_upper_and_lower_days() -> None:
    upper = (1, 2, 4, 5)
    assert detect_style(cycle(upper, LEGS), LIBRARY) == Style.UPPER_LOWER


def test_a_day_for_each_muscle_is_a_classic_split() -> None:
    chest, back, shoulders, arms = (1,), (4,), (9,), (5, 3)
    assert detect_style(cycle(chest, back, LEGS, shoulders, arms), LIBRARY) == Style.BRO_SPLIT


def test_too_few_workouts_say_nothing() -> None:
    assert detect_style(cycle((1, 4, 7), rounds=4), LIBRARY) is None
    assert detect_style([], {}) is None
