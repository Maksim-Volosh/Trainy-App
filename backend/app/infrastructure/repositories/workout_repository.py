from datetime import date
from itertools import groupby

from sqlalchemy import func, insert, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import Muscle
from app.domain.entities.workout import (
    HistoryEntry,
    NewImportedSetEntity,
    SetEntity,
    SetType,
    WorkoutSource,
)
from app.domain.interfaces.workout_repository import IWorkoutRepository
from app.infrastructure.models import (
    ExerciseModel,
    SetModel,
    WorkoutExerciseModel,
    WorkoutModel,
)

# First key of the two-key advisory lock, so other kinds of locks cannot collide.
_WORKOUTS_LOCK = 1


class WorkoutRepository(IWorkoutRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_user(self, user_id: int) -> None:
        await self._session.execute(select(func.pg_advisory_xact_lock(_WORKOUTS_LOCK, user_id)))

    async def existing_import_keys(self, keys: list[str]) -> set[str]:
        statement = select(SetModel.import_key).where(SetModel.import_key.in_(keys))
        return {key for key in await self._session.scalars(statement) if key is not None}

    async def add_imported_sets(self, user_id: int, sets: list[NewImportedSetEntity]) -> int:
        if not sets:
            return 0
        days = {new.performed_on for new in sets}
        imported = (
            WorkoutModel.user_id == user_id,
            WorkoutModel.source == WorkoutSource.IMPORT,
        )
        query = select(WorkoutModel.performed_on, WorkoutModel.id).where(
            *imported, WorkoutModel.performed_on.in_(days)
        )
        workout_ids = {day: workout_id for day, workout_id in await self._session.execute(query)}

        new_workouts = [
            WorkoutModel(user_id=user_id, performed_on=day, source=WorkoutSource.IMPORT)
            for day in sorted(days - workout_ids.keys())
        ]
        self._session.add_all(new_workouts)
        await self._session.flush()
        workout_ids |= {workout.performed_on: workout.id for workout in new_workouts}

        parts = (
            select(WorkoutExerciseModel, func.count(SetModel.id))
            .outerjoin(SetModel, SetModel.workout_exercise_id == WorkoutExerciseModel.id)
            .where(WorkoutExerciseModel.workout_id.in_(workout_ids.values()))
            .group_by(WorkoutExerciseModel.id)
        )
        by_exercise: dict[tuple[int, int], WorkoutExerciseModel] = {}
        set_counts: dict[tuple[int, int], int] = {}
        exercise_counts: dict[int, int] = {}
        for part, count in await self._session.execute(parts):
            by_exercise[part.workout_id, part.exercise_id] = part
            set_counts[part.workout_id, part.exercise_id] = count
            exercise_counts[part.workout_id] = exercise_counts.get(part.workout_id, 0) + 1

        # `sets` keeps the order of the file, which gives the order of the exercises.
        for new in sets:
            workout_id = workout_ids[new.performed_on]
            if (workout_id, new.exercise_id) not in by_exercise:
                part = WorkoutExerciseModel(
                    workout_id=workout_id,
                    exercise_id=new.exercise_id,
                    position=exercise_counts.get(workout_id, 0),
                )
                self._session.add(part)
                by_exercise[workout_id, new.exercise_id] = part
                exercise_counts[workout_id] = part.position + 1
        await self._session.flush()

        rows = []
        for new in sets:
            key = (workout_ids[new.performed_on], new.exercise_id)
            position = set_counts.get(key, 0)
            set_counts[key] = position + 1
            rows.append(
                {
                    "workout_exercise_id": by_exercise[key].id,
                    "position": position,
                    "type": SetType.WORK,
                    "weight": new.weight,
                    "reps": new.reps,
                    "note": new.note,
                    "import_key": new.import_key,
                }
            )
        await self._session.execute(insert(SetModel), rows)
        return len(new_workouts)

    async def used_exercise_ids(self, user_id: int) -> set[int]:
        statement = (
            select(WorkoutExerciseModel.exercise_id)
            .join(WorkoutModel, WorkoutModel.id == WorkoutExerciseModel.workout_id)
            .where(WorkoutModel.user_id == user_id)
            .distinct()
        )
        return set(await self._session.scalars(statement))

    async def history(
        self, user_id: int, exercise_id: int, limit: int | None
    ) -> list[HistoryEntry]:
        latest = (
            select(
                WorkoutModel.id,
                WorkoutModel.performed_on,
                WorkoutModel.source,
                WorkoutModel.light_week,
            )
            .join(WorkoutExerciseModel, WorkoutExerciseModel.workout_id == WorkoutModel.id)
            .join(SetModel, SetModel.workout_exercise_id == WorkoutExerciseModel.id)
            .where(
                WorkoutModel.user_id == user_id,
                WorkoutExerciseModel.exercise_id == exercise_id,
            )
            .group_by(WorkoutModel.id)
            .order_by(WorkoutModel.performed_on.desc(), WorkoutModel.id.desc())
            .limit(limit)
            .subquery()
        )
        statement = (
            select(
                latest.c.id, latest.c.performed_on, latest.c.source, latest.c.light_week, SetModel
            )
            .join(WorkoutExerciseModel, WorkoutExerciseModel.workout_id == latest.c.id)
            .join(SetModel, SetModel.workout_exercise_id == WorkoutExerciseModel.id)
            .where(WorkoutExerciseModel.exercise_id == exercise_id)
            .order_by(
                latest.c.performed_on.desc(),
                latest.c.id.desc(),
                WorkoutExerciseModel.position,
                SetModel.position,
                SetModel.id,
            )
        )
        rows = (await self._session.execute(statement)).all()
        return [
            HistoryEntry(
                workout_id=workout_id,
                performed_on=day,
                sets=tuple(
                    SetEntity(
                        type=SetType(model.type),
                        weight=model.weight,
                        reps=model.reps,
                        reps_in_reserve=model.reps_in_reserve,
                        note=model.note,
                        distance_km=model.distance_km,
                        timed=model.timed,
                    )
                    for *_, model in group
                ),
                imported=source == WorkoutSource.IMPORT,
                light_week=light,
            )
            for (workout_id, day, source, light), group in groupby(
                rows, key=lambda row: (row[0], row[1], row[2], row[3])
            )
        ]

    async def days_loading(self, user_id: int, muscles: tuple[Muscle, ...]) -> list[date]:
        statement = (
            select(WorkoutModel.performed_on)
            .join(WorkoutExerciseModel, WorkoutExerciseModel.workout_id == WorkoutModel.id)
            .join(SetModel, SetModel.workout_exercise_id == WorkoutExerciseModel.id)
            .where(WorkoutModel.user_id == user_id)
            .distinct()
            .order_by(WorkoutModel.performed_on)
        )
        if muscles:
            wanted = list(muscles)
            statement = statement.join(
                ExerciseModel, ExerciseModel.id == WorkoutExerciseModel.exercise_id
            ).where(
                or_(
                    ExerciseModel.primary_muscles.overlap(wanted),
                    ExerciseModel.secondary_muscles.overlap(wanted),
                )
            )
        return list(await self._session.scalars(statement))
