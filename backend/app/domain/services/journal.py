"""The workouts of a user seen exercise by exercise, as the engine reads them."""

from dataclasses import dataclass
from datetime import date

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.workout import (
    HistoryEntry,
    LoggedSetEntity,
    SetEntity,
    WorkoutEntity,
)
from app.engine.config import EngineConfig
from app.engine.progress import Progress, Status, judge_progress
from app.engine.records import Record, find_records
from app.engine.rules import rest_of_muscles
from app.engine.types import BreakReason, Kind, Session, SetFact


@dataclass(frozen=True)
class Performance:
    """One exercise in one workout."""

    workout_id: int
    day: date
    sets: tuple[LoggedSetEntity, ...]


def map_set_to_fact(item: LoggedSetEntity) -> SetFact:
    values = item.values
    return SetFact(Kind(values.type), values.weight, values.reps, values.reps_in_reserve)


def map_performance_to_session(performance: Performance) -> Session:
    return Session(performance.day, tuple(map_set_to_fact(s) for s in performance.sets))


def map_performance_to_history(performance: Performance) -> HistoryEntry:
    return HistoryEntry(
        performance.workout_id,
        performance.day,
        tuple(
            SetEntity(v.type, v.weight, v.reps, v.reps_in_reserve, v.note)
            for v in (s.values for s in performance.sets)
        ),
    )


def performances(workouts: list[WorkoutEntity], exercise_id: int) -> list[Performance]:
    """Workouts where the exercise was actually done, in the order of the given list."""
    result = []
    for workout in workouts:
        sets = tuple(
            s for item in workout.exercises if item.exercise_id == exercise_id for s in item.sets
        )
        if sets:
            result.append(Performance(workout.id, workout.performed_on, sets))
    return result


def muscle_days(
    workouts: list[WorkoutEntity],
    exercises: dict[int, ExerciseEntity],
    muscles: tuple[Muscle, ...],
) -> list[date]:
    """Sorted days with a set for any of the muscles; every workout day without them."""
    wanted = set(muscles)
    days = set()
    for workout in workouts:
        for item in workout.exercises:
            exercise = exercises.get(item.exercise_id)
            if not item.sets or exercise is None:
                continue
            loaded = {*exercise.primary_muscles, *exercise.secondary_muscles}
            if not wanted or wanted & loaded:
                days.add(workout.performed_on)
    return sorted(days)


def unwell_days(workouts: list[WorkoutEntity]) -> list[date]:
    """Workouts the user came to after sickness or an injury."""
    unwell = (BreakReason.SICK, BreakReason.INJURY)
    return sorted(w.performed_on for w in workouts if w.break_reason in unwell)


def records_by_set(
    done: list[Performance], days: list[date], config: EngineConfig
) -> dict[int, Record]:
    sessions = tuple(map_performance_to_session(p) for p in done)
    loaded = tuple(days)

    def after_break(index: int) -> bool:
        rest = rest_of_muscles(loaded, sessions[index - 1].day, sessions[index].day)
        return rest >= config.record_break_days

    marks = find_records(sessions, after_break, config)
    return {
        item.id: mark
        for performance, per_set in zip(done, marks, strict=True)
        for item, mark in zip(performance.sets, per_set, strict=True)
        if mark is not None
    }


def progress_of(
    done: list[Performance], days: list[date], today: date, config: EngineConfig
) -> Progress:
    """Judged by the workouts since the latest long break.

    A week or two off is ordinary life: the status stays.
    """
    loaded = tuple(days)
    sessions = tuple(map_performance_to_session(p) for p in done)
    start = 0
    for index in range(1, len(sessions)):
        rest = rest_of_muscles(loaded, sessions[index - 1].day, sessions[index].day)
        if rest >= config.status_break_days:
            start = index
    if sessions and rest_of_muscles(loaded, sessions[-1].day, today) >= config.status_break_days:
        return Progress(Status.LOW_DATA, ())
    return judge_progress(sessions[start:], config)
