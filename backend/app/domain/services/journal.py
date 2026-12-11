"""The workouts of a user seen exercise by exercise, as the engine reads them."""

from dataclasses import dataclass
from datetime import date

from app.domain.entities.exercise import ExerciseEntity, Muscle
from app.domain.entities.program import DayExerciseEntity
from app.domain.entities.workout import (
    FeltEasier,
    HistoryEntry,
    LoggedSetEntity,
    SetEntity,
    WorkoutEntity,
    WorkoutSource,
)
from app.engine.config import EngineConfig
from app.engine.progress import Progress, Status, judge_progress
from app.engine.records import Record, find_records
from app.engine.rules import personal_break_share, rest_of_muscles
from app.engine.types import (
    BreakReason,
    Kind,
    PastExercise,
    PersonalBreak,
    Session,
    SetFact,
)


@dataclass(frozen=True)
class Performance:
    """One exercise in one workout."""

    workout_id: int
    day: date
    sets: tuple[LoggedSetEntity, ...]
    imported: bool = False


def map_set_to_fact(item: LoggedSetEntity) -> SetFact:
    values = item.values
    return SetFact(Kind(values.type), values.weight, values.reps, values.reps_in_reserve)


def map_performance_to_session(performance: Performance) -> Session:
    sets = tuple(map_set_to_fact(s) for s in performance.sets)
    return Session(performance.day, sets, performance.imported)


def map_performance_to_history(performance: Performance) -> HistoryEntry:
    return HistoryEntry(
        performance.workout_id,
        performance.day,
        tuple(
            SetEntity(v.type, v.weight, v.reps, v.reps_in_reserve, v.note)
            for v in (s.values for s in performance.sets)
        ),
        performance.imported,
    )


def performances(workouts: list[WorkoutEntity], exercise_id: int) -> list[Performance]:
    """Workouts where the exercise was actually done, in the order of the given list."""
    result = []
    for workout in workouts:
        sets = tuple(
            s for item in workout.exercises if item.exercise_id == exercise_id for s in item.sets
        )
        if sets:
            imported = workout.source == WorkoutSource.IMPORT
            result.append(Performance(workout.id, workout.performed_on, sets, imported))
    return result


def felt_easier_last(workouts: list[WorkoutEntity], exercise_id: int) -> bool:
    """The user's answer after the latest workout with the exercise; workouts are oldest first."""
    done = performances(workouts, exercise_id)
    if not done:
        return False
    answers = {w.id: w.felt_easier for w in workouts}
    return answers[done[-1].workout_id] == FeltEasier.YES


def latest_plan(
    plans: list[tuple[int, DayExerciseEntity]], workouts: list[WorkoutEntity], exercise_id: int
) -> DayExerciseEntity:
    """The target of the program day the exercise was done in last, or of the first day.

    plans are (day ID, target) in the order of the days; workouts are oldest first.
    """
    by_day: dict[int, DayExerciseEntity] = {}
    for day_id, plan in plans:
        by_day.setdefault(day_id, plan)
    for workout in reversed(workouts):
        if workout.program_day_id in by_day and any(
            item.exercise_id == exercise_id and item.sets for item in workout.exercises
        ):
            return by_day[workout.program_day_id]
    return plans[0][1]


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


def personal_break(
    workouts: list[WorkoutEntity],
    exercises: dict[int, ExerciseEntity],
    config: EngineConfig,
) -> PersonalBreak | None:
    """What the user lost over their past pauses, judged over all their exercises."""
    past = []
    for exercise_id in {item.exercise_id for w in workouts for item in w.exercises}:
        exercise = exercises.get(exercise_id)
        if exercise is None:
            continue
        sessions = tuple(map_performance_to_session(p) for p in performances(workouts, exercise_id))
        loaded = tuple(muscle_days(workouts, exercises, exercise.primary_muscles))
        past.append(PastExercise(sessions, loaded))
    return personal_break_share(past, tuple(unwell_days(workouts)), config)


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


def sessions_since_break(
    done: list[Performance], days: list[date], today: date, config: EngineConfig
) -> tuple[Session, ...] | None:
    """The workouts progress is judged by: those since the latest long break.

    A week or two off is ordinary life: the status stays. A long pause of the muscles, or
    a longer one of the exercise itself, starts it again; None while it lasts.
    """
    loaded = tuple(days)
    sessions = tuple(map_performance_to_session(p) for p in done)
    start = 0
    for index in range(1, len(sessions)):
        rest = rest_of_muscles(loaded, sessions[index - 1].day, sessions[index].day)
        gap = (sessions[index].day - sessions[index - 1].day).days
        if rest >= config.status_break_days or gap >= config.status_gap_days:
            start = index
    if sessions and (
        rest_of_muscles(loaded, sessions[-1].day, today) >= config.status_break_days
        or (today - sessions[-1].day).days >= config.status_gap_days
    ):
        return None
    return sessions[start:]


def progress_of(
    done: list[Performance], days: list[date], today: date, config: EngineConfig
) -> Progress:
    sessions = sessions_since_break(done, days, today, config)
    if sessions is None:
        return Progress(Status.LOW_DATA, ())
    return judge_progress(sessions, config)
