from datetime import UTC, date, datetime, timedelta

from app.domain.entities.workout import (
    Hardship,
    WorkoutEntity,
    WorkoutExerciseEntity,
    WorkoutSource,
)
from app.domain.services.journal import tired_streak
from app.engine.config import EngineConfig

TODAY = date(2026, 12, 17)
CONFIG = EngineConfig()


def _workout(days_ago: int, hardship: Hardship | None, id: int = 1) -> WorkoutEntity:
    day = TODAY - timedelta(days=days_ago)
    stamp = datetime(day.year, day.month, day.day, 18, tzinfo=UTC)
    return WorkoutEntity(
        id=id,
        user_id=1,
        performed_on=day,
        source=WorkoutSource.PROGRAM,
        started_at=stamp,
        finished_at=stamp,
        program_day_id=None,
        day_name=None,
        feeling=None,
        felt_easier=None,
        note=None,
        break_reason=None,
        rest=None,
        exercises=(
            WorkoutExerciseEntity(
                id=id,
                exercise_id=1,
                plan=None,
                replaced_exercise_id=None,
                replace_reason=None,
                sets=(),
                hardship=hardship,
            ),
        ),
    )


def test_three_tired_workouts_in_a_row_give_the_hint() -> None:
    workouts = [_workout(d, Hardship.NO_ENERGY, i) for i, d in enumerate((7, 4, 2))]
    assert tired_streak(workouts, TODAY, CONFIG)


def test_one_normal_workout_breaks_the_streak() -> None:
    workouts = [
        _workout(7, Hardship.NO_ENERGY, 1),
        _workout(4, None, 2),
        _workout(2, Hardship.NO_ENERGY, 3),
    ]
    assert not tired_streak(workouts, TODAY, CONFIG)


def test_too_few_workouts_give_no_hint() -> None:
    workouts = [_workout(4, Hardship.NO_ENERGY, 1), _workout(2, Hardship.NO_ENERGY, 2)]
    assert not tired_streak(workouts, TODAY, CONFIG)


def test_an_old_streak_gives_no_hint() -> None:
    workouts = [_workout(d, Hardship.NO_ENERGY, i) for i, d in enumerate((40, 38, 36))]
    assert not tired_streak(workouts, TODAY, CONFIG)


def test_sickness_is_not_the_same_as_no_energy() -> None:
    workouts = [_workout(d, Hardship.SICK, i) for i, d in enumerate((7, 4, 2))]
    assert not tired_streak(workouts, TODAY, CONFIG)
