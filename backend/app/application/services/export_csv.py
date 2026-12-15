"""The export of all workouts.

CSV in UTF-8 with a BOM (so that Excel reads Russian), comma separated, one line per set,
oldest first. Columns:

- date: day of the workout, YYYY-MM-DD;
- time: when the set was recorded, HH:MM in UTC; empty for imported sets;
- workout: name of the program day; empty for an empty or imported workout;
- exercise, exercise_en: Russian name and, for library exercises, the English one;
- set: number of the set within the exercise, from 1;
- type: work, warmup, drop or failure;
- weight_kg: as recorded; negative means assistance;
- weight_type: total, per_dumbbell, added or assisted;
- reps: repetitions, or seconds when `record_type` is time or cardio, or `timed` is 1;
- reps_in_reserve: 0-4 (4 means four or more), empty if not marked;
- note;
- record_type: weighted, reps, flex, time or cardio;
- timed: 1 when the reps of the set are seconds (an exercise done by reps or by time);
- distance_km: of a cardio set, empty if not marked.
"""

import csv
import io

from app.domain.entities.exercise import ExerciseEntity, ExerciseSettingsEntity
from app.domain.entities.workout import WorkoutEntity

COLUMNS = (
    "date",
    "time",
    "workout",
    "exercise",
    "exercise_en",
    "set",
    "type",
    "weight_kg",
    "weight_type",
    "reps",
    "reps_in_reserve",
    "note",
    "record_type",
    "timed",
    "distance_km",
)
# A cell starting with one of these is run as a formula by spreadsheets.
_FORMULA_STARTS = ("=", "+", "-", "@")


def _text(value: str | None) -> str:
    if not value:
        return ""
    return f"'{value}" if value.startswith(_FORMULA_STARTS) else value


def workouts_to_csv(
    workouts: list[WorkoutEntity],
    exercises: dict[int, ExerciseEntity],
    settings: dict[int, ExerciseSettingsEntity],
) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for workout in workouts:
        numbers: dict[int, int] = {}
        for item in workout.exercises:
            exercise = exercises[item.exercise_id]
            own = settings.get(exercise.id)
            weight_type = (own and own.weight_type) or exercise.weight_type
            for logged in item.sets:
                values = logged.values
                numbers[exercise.id] = numbers.get(exercise.id, 0) + 1
                writer.writerow(
                    (
                        workout.performed_on.isoformat(),
                        logged.done_at.strftime("%H:%M") if logged.done_at else "",
                        _text(workout.day_name),
                        _text(exercise.name),
                        _text(exercise.name_en),
                        numbers[exercise.id],
                        values.type,
                        f"{values.weight.normalize():f}",
                        weight_type,
                        values.reps,
                        "" if values.reps_in_reserve is None else values.reps_in_reserve,
                        _text(values.note),
                        exercise.record_type.value,
                        1 if values.timed else 0,
                        "" if values.distance_km is None else f"{values.distance_km.normalize():f}",
                    )
                )
    return buffer.getvalue().encode("utf-8-sig")
