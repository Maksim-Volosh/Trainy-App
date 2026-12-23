"""The workouts of a user seen exercise by exercise, as the engine reads them."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity, Muscle, RecordType, WeightType
from app.domain.entities.program import DayExerciseEntity
from app.domain.entities.workout import (
    FeltEasier,
    Hardship,
    HistoryEntry,
    LoggedSetEntity,
    SetEntity,
    WorkoutEntity,
    WorkoutSource,
)
from app.engine.config import EngineConfig
from app.engine.progress import Progress, judge_progress
from app.engine.records import Record, find_records, standing_records
from app.engine.rules import personal_break_share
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
    light_week: bool = False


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
            SetEntity(v.type, v.weight, v.reps, v.reps_in_reserve, v.note, v.distance_km, v.timed)
            for v in (s.values for s in performance.sets)
        ),
        performance.imported,
        performance.light_week,
    )


def usual(done: list[Performance]) -> list[Performance]:
    """Without the light weeks: less was done there on purpose, so strength is not seen."""
    return [p for p in done if not p.light_week]


def performances(workouts: list[WorkoutEntity], exercise_id: int) -> list[Performance]:
    """Workouts where the exercise was actually done, in the order of the given list."""
    result = []
    for workout in workouts:
        sets = tuple(
            s for item in workout.exercises if item.exercise_id == exercise_id for s in item.sets
        )
        if sets:
            imported = workout.source == WorkoutSource.IMPORT
            result.append(
                Performance(workout.id, workout.performed_on, sets, imported, workout.light_week)
            )
    return result


def felt_easier_last(workouts: list[WorkoutEntity], exercise_id: int) -> bool:
    """The user's answer after the latest workout with the exercise; workouts are oldest first."""
    done = usual(performances(workouts, exercise_id))
    if not done:
        return False
    answers = {w.id: w.felt_easier for w in workouts}
    return answers[done[-1].workout_id] == FeltEasier.YES


def excused_days(
    workouts: list[WorkoutEntity], exercise_id: int, readiness: bool, config: EngineConfig
) -> list[date]:
    """Days a weaker result says nothing about strength; workouts are oldest first.

    The user came feeling so-so or after sickness, cut the exercise short, marked pain in it,
    or had not done it for a while.
    """
    days: list[date] = []
    last: date | None = None
    for workout in workouts:
        items = [e for e in workout.exercises if e.exercise_id == exercise_id]
        if not any(item.sets for item in items):
            continue
        if (
            (readiness and workout.feeling in (1, 2))
            or workout.break_reason in (BreakReason.SICK, BreakReason.INJURY)
            or any(item.hardship or item.pain_area for item in items)
            or (
                last is not None
                and (workout.performed_on - last).days >= config.exercise_break_days
            )
        ):
            days.append(workout.performed_on)
        last = workout.performed_on
    return days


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


def tired_streak(workouts: list[WorkoutEntity], today: date, config: EngineConfig) -> bool:
    """The latest workouts all had an exercise cut short for lack of energy, and it is recent."""
    done = [w for w in workouts if not w.is_active]
    latest = done[-config.tired_streak :]
    if len(latest) < config.tired_streak:
        return False
    if (today - latest[-1].performed_on).days > config.tired_streak_days:
        return False
    return all(any(e.hardship == Hardship.NO_ENERGY for e in w.exercises) for w in latest)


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
        done = usual(performances(workouts, exercise_id))
        sessions = tuple(map_performance_to_session(p) for p in done)
        loaded = tuple(muscle_days(workouts, exercises, exercise.primary_muscles))
        past.append(PastExercise(sessions, loaded))
    return personal_break_share(past, tuple(unwell_days(workouts)), config)


def records_by_set(
    done: list[Performance], config: EngineConfig, standing: bool = False
) -> dict[int, Record]:
    """With `standing`, a gold cup stays only on a set no later set has beaten."""
    sessions = tuple(map_performance_to_session(p) for p in done)

    def rest(index: int) -> int:
        # The break of a record is the break of the exercise itself.
        return (sessions[index].day - sessions[index - 1].day).days

    def after_break(index: int) -> bool:
        return rest(index) >= config.record_break_days

    marks = find_records(sessions, after_break, config, rest)
    if standing:
        marks = standing_records(sessions, marks)
    return {
        item.id: mark
        for performance, per_set in zip(done, marks, strict=True)
        for item, mark in zip(performance.sets, per_set, strict=True)
        if mark is not None
    }


def body_of(weight_type: str, body_weight: Decimal | None, config: EngineConfig) -> Decimal:
    """What progress adds to each weight: the body, for weight on top of it or help."""
    if weight_type not in (WeightType.ADDED, WeightType.ASSISTED):
        return Decimal(0)
    return body_weight or config.unknown_body_weight


def progress_of(
    done: list[Performance],
    today: date,
    config: EngineConfig,
    body: Decimal = Decimal(0),
    since: date | None = None,
) -> Progress:
    sessions = tuple(map_performance_to_session(p) for p in usual(done))
    return judge_progress(sessions, today, config, body, since)


def goal_set(exercise: ExerciseEntity, custom: bool) -> bool:
    """Whether a target means something: the usual one is only for exercises with weight.

    Time and cardio keep a goal in time, repetitions a range, but only when the program was
    given one by hand; otherwise the exercise is only written down.
    """
    return exercise.record_type == RecordType.WEIGHTED or custom
