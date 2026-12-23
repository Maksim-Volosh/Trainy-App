from dataclasses import asdict
from datetime import datetime
from typing import Any

from sqlalchemy import case, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.preferences import Area
from app.domain.entities.workout import (
    FeltEasier,
    Hardship,
    LoggedSetEntity,
    NewWorkoutEntity,
    NewWorkoutExerciseEntity,
    PlanEntity,
    RemovedExerciseEntity,
    ReplaceReason,
    RestEntity,
    SetType,
    SetValues,
    TrimEntity,
    WarmupMode,
    WorkoutDetails,
    WorkoutEntity,
    WorkoutExerciseEntity,
    WorkoutSource,
)
from app.domain.interfaces.workout_log_repository import IWorkoutLogRepository
from app.engine.types import BreakReason, Progression, Scheme
from app.infrastructure.models import SetModel, WorkoutExerciseModel, WorkoutModel


def map_model_to_set(model: SetModel) -> LoggedSetEntity:
    return LoggedSetEntity(
        id=model.id,
        values=SetValues(
            type=SetType(model.type),
            weight=model.weight,
            reps=model.reps,
            reps_in_reserve=model.reps_in_reserve,
            note=model.note,
            distance_km=model.distance_km,
            timed=model.timed,
        ),
        done_at=model.done_at,
        client_key=model.client_key,
    )


def map_model_to_workout_exercise(
    model: WorkoutExerciseModel, sets: list[LoggedSetEntity]
) -> WorkoutExerciseEntity:
    plan = None
    if model.scheme is not None:
        # A reps range of 0 is "no goal": an exercise without weight that has none.
        assert model.sets and model.reps_low is not None and model.reps_high is not None
        plan = PlanEntity(
            Scheme(model.scheme),
            model.sets,
            model.reps_low,
            model.reps_high,
            model.rest_seconds,
            Progression(model.progression or Progression.REPS),
            None if model.warmup is None else WarmupMode(model.warmup),
        )
    reason = model.replace_reason
    return WorkoutExerciseEntity(
        id=model.id,
        exercise_id=model.exercise_id,
        plan=plan,
        replaced_exercise_id=model.replaced_exercise_id,
        replace_reason=None if reason is None else ReplaceReason(reason),
        sets=tuple(sets),
        pain_area=None if model.pain_area is None else Area(model.pain_area),
        superset_group=model.superset_group,
        hardship=None if model.hardship is None else Hardship(model.hardship),
    )


def map_model_to_workout(
    model: WorkoutModel, exercises: list[WorkoutExerciseEntity]
) -> WorkoutEntity:
    rest = None
    if model.rest_ends_at and model.rest_seconds and model.rest_workout_exercise_id:
        rest = RestEntity(model.rest_ends_at, model.rest_seconds, model.rest_workout_exercise_id)
    return WorkoutEntity(
        id=model.id,
        user_id=model.user_id,
        performed_on=model.performed_on,
        source=WorkoutSource(model.source),
        started_at=model.started_at,
        finished_at=model.finished_at,
        program_day_id=model.program_day_id,
        day_name=model.day_name,
        feeling=model.feeling,
        felt_easier=None if model.felt_easier is None else FeltEasier(model.felt_easier),
        note=model.note,
        break_reason=None if model.break_reason is None else BreakReason(model.break_reason),
        rest=rest,
        exercises=tuple(exercises),
        time_budget=model.time_budget,
        trim=map_json_to_trim(model.trimmed),
        light_week=model.light_week,
    )


def map_trim_to_json(trim: TrimEntity | None) -> dict[str, Any] | None:
    if trim is None:
        return None
    return {
        "short_warmup": trim.short_warmup,
        "removed": [
            {"exercise_id": item.exercise_id, "reason": item.reason, **asdict(item.plan)}
            for item in trim.removed
        ],
    }


def map_json_to_trim(data: dict[str, Any] | None) -> TrimEntity | None:
    if data is None:
        return None
    return TrimEntity(
        short_warmup=bool(data.get("short_warmup")),
        removed=tuple(
            RemovedExerciseEntity(
                item["exercise_id"],
                PlanEntity(
                    Scheme(item["scheme"]),
                    item["sets"],
                    item["reps_low"],
                    item["reps_high"],
                    item.get("rest_seconds"),
                    Progression(item["progression"]),
                ),
                None if item.get("reason") is None else Hardship(item["reason"]),
            )
            for item in data.get("removed", [])
        ),
    )


def _plan_columns(exercise: NewWorkoutExerciseEntity) -> dict[str, object]:
    plan = exercise.plan
    return {
        "exercise_id": exercise.exercise_id,
        "scheme": plan.scheme,
        "sets": plan.sets,
        "reps_low": plan.reps_low,
        "reps_high": plan.reps_high,
        "progression": plan.progression,
        "rest_seconds": plan.rest_seconds,
        "warmup": plan.warmup,
        "replaced_exercise_id": exercise.replaced_exercise_id,
        "replace_reason": exercise.replace_reason,
        "superset_group": exercise.superset_group,
    }


class WorkoutLogRepository(IWorkoutLogRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _load(self, *conditions: object) -> list[WorkoutEntity]:
        # populate_existing: the same request reads a workout again after changing it.
        fresh = {"populate_existing": True}
        workouts = list(
            await self._session.scalars(
                select(WorkoutModel)
                .where(*conditions)  # type: ignore[arg-type]
                .order_by(
                    WorkoutModel.performed_on,
                    WorkoutModel.started_at.asc().nulls_first(),
                    WorkoutModel.id,
                )
                .execution_options(**fresh)
            )
        )
        if not workouts:
            return []
        ids = [w.id for w in workouts]
        exercises = list(
            await self._session.scalars(
                select(WorkoutExerciseModel)
                .where(WorkoutExerciseModel.workout_id.in_(ids))
                .order_by(WorkoutExerciseModel.position, WorkoutExerciseModel.id)
                .execution_options(**fresh)
            )
        )
        sets: dict[int, list[LoggedSetEntity]] = {}
        statement = (
            select(SetModel)
            .join(WorkoutExerciseModel, WorkoutExerciseModel.id == SetModel.workout_exercise_id)
            .where(WorkoutExerciseModel.workout_id.in_(ids))
            .order_by(SetModel.position, SetModel.id)
            .execution_options(**fresh)
        )
        for model in await self._session.scalars(statement):
            sets.setdefault(model.workout_exercise_id, []).append(map_model_to_set(model))
        by_workout: dict[int, list[WorkoutExerciseEntity]] = {}
        for item in exercises:
            mapped = map_model_to_workout_exercise(item, sets.get(item.id, []))
            by_workout.setdefault(item.workout_id, []).append(mapped)
        return [map_model_to_workout(w, by_workout.get(w.id, [])) for w in workouts]

    async def list_all(self, user_id: int) -> list[WorkoutEntity]:
        return await self._load(WorkoutModel.user_id == user_id)

    async def get(self, workout_id: int, user_id: int) -> WorkoutEntity | None:
        found = await self._load(WorkoutModel.id == workout_id, WorkoutModel.user_id == user_id)
        return found[0] if found else None

    async def active(self, user_id: int) -> WorkoutEntity | None:
        found = await self._load(
            WorkoutModel.user_id == user_id,
            WorkoutModel.finished_at.is_(None),
            WorkoutModel.source != WorkoutSource.IMPORT,
        )
        return found[0] if found else None

    async def create(self, workout: NewWorkoutEntity) -> int:
        model = WorkoutModel(
            user_id=workout.user_id,
            performed_on=workout.performed_on,
            source=workout.source,
            started_at=workout.started_at,
            program_day_id=workout.program_day_id,
            day_name=workout.day_name,
            break_reason=workout.break_reason,
            time_budget=workout.time_budget,
            trimmed=map_trim_to_json(workout.trim),
            light_week=workout.light_week,
        )
        self._session.add(model)
        await self._session.flush()
        self._session.add_all(
            WorkoutExerciseModel(workout_id=model.id, position=position, **_plan_columns(item))
            for position, item in enumerate(workout.exercises)
        )
        await self._session.flush()
        return model.id

    async def save_details(self, workout_id: int, details: WorkoutDetails) -> None:
        await self._session.execute(
            update(WorkoutModel)
            .where(WorkoutModel.id == workout_id)
            .values(
                feeling=details.feeling,
                felt_easier=details.felt_easier,
                note=details.note,
                break_reason=details.break_reason,
            )
        )

    async def mark_pain(self, workout_exercise_id: int, area: Area) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id == workout_exercise_id)
            .values(pain_area=area)
        )

    async def set_superset(self, workout_exercise_ids: list[int], group: int | None) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id.in_(workout_exercise_ids))
            .values(superset_group=group)
        )

    async def set_hardship(self, workout_exercise_id: int, reason: Hardship) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id == workout_exercise_id)
            .values(hardship=reason)
        )

    async def set_planned_sets(self, workout_exercise_id: int, sets: int) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id == workout_exercise_id)
            .values(sets=sets)
        )

    async def save_trim(self, workout_id: int, trim: TrimEntity) -> None:
        await self._session.execute(
            update(WorkoutModel)
            .where(WorkoutModel.id == workout_id)
            .values(trimmed=map_trim_to_json(trim))
        )

    async def finish(self, workout_id: int, finished_at: datetime) -> None:
        await self._session.execute(
            update(WorkoutModel)
            .where(WorkoutModel.id == workout_id)
            .values(
                finished_at=finished_at,
                rest_ends_at=None,
                rest_seconds=None,
                rest_workout_exercise_id=None,
            )
        )

    async def delete(self, workout_id: int) -> None:
        await self._session.execute(delete(WorkoutModel).where(WorkoutModel.id == workout_id))

    async def add_exercise(
        self, workout_id: int, exercise: NewWorkoutExerciseEntity, position: int
    ) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(
                WorkoutExerciseModel.workout_id == workout_id,
                WorkoutExerciseModel.position >= position,
            )
            .values(position=WorkoutExerciseModel.position + 1)
        )
        self._session.add(
            WorkoutExerciseModel(
                workout_id=workout_id, position=position, **_plan_columns(exercise)
            )
        )
        await self._session.flush()

    async def replace_exercise(
        self, workout_exercise_id: int, exercise: NewWorkoutExerciseEntity
    ) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id == workout_exercise_id)
            .values(**_plan_columns(exercise))
        )

    async def remove_exercise(self, workout_exercise_id: int) -> None:
        await self._session.execute(
            delete(WorkoutExerciseModel).where(WorkoutExerciseModel.id == workout_exercise_id)
        )

    async def reorder(self, workout_id: int, workout_exercise_ids: list[int]) -> None:
        positions = {item: position for position, item in enumerate(workout_exercise_ids)}
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(
                WorkoutExerciseModel.workout_id == workout_id,
                WorkoutExerciseModel.id.in_(positions),
            )
            .values(position=case(positions, value=WorkoutExerciseModel.id))
        )

    async def set_exercise_rest(self, workout_exercise_id: int, seconds: int) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id == workout_exercise_id)
            .values(rest_seconds=seconds)
        )

    async def set_warmup(self, workout_exercise_id: int, mode: WarmupMode | None) -> None:
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.id == workout_exercise_id)
            .values(warmup=mode)
        )

    async def add_set(
        self, workout_exercise_id: int, values: SetValues, client_key: str, done_at: datetime
    ) -> None:
        last = await self._session.scalar(
            select(func.max(SetModel.position)).where(
                SetModel.workout_exercise_id == workout_exercise_id
            )
        )
        self._session.add(
            SetModel(
                workout_exercise_id=workout_exercise_id,
                position=0 if last is None else last + 1,
                type=values.type,
                weight=values.weight,
                reps=values.reps,
                reps_in_reserve=values.reps_in_reserve,
                note=values.note,
                distance_km=values.distance_km,
                timed=values.timed,
                client_key=client_key,
                done_at=done_at,
            )
        )
        await self._session.flush()

    async def update_set(self, set_id: int, values: SetValues) -> None:
        await self._session.execute(
            update(SetModel)
            .where(SetModel.id == set_id)
            .values(
                type=values.type,
                weight=values.weight,
                reps=values.reps,
                reps_in_reserve=values.reps_in_reserve,
                note=values.note,
                distance_km=values.distance_km,
                timed=values.timed,
            )
        )

    async def delete_set(self, set_id: int) -> None:
        await self._session.execute(delete(SetModel).where(SetModel.id == set_id))

    async def reorder_sets(self, workout_exercise_id: int, set_ids: list[int]) -> None:
        positions = {item: position for position, item in enumerate(set_ids)}
        await self._session.execute(
            update(SetModel)
            .where(
                SetModel.workout_exercise_id == workout_exercise_id,
                SetModel.id.in_(positions),
            )
            .values(position=case(positions, value=SetModel.id))
        )

    async def set_rest(self, workout_id: int, rest: RestEntity | None) -> None:
        await self._session.execute(
            update(WorkoutModel)
            .where(WorkoutModel.id == workout_id)
            .values(
                rest_ends_at=rest and rest.ends_at,
                rest_seconds=rest and rest.seconds,
                rest_workout_exercise_id=rest and rest.workout_exercise_id,
            )
        )
