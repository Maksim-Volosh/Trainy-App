from dataclasses import asdict

from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import Muscle, RecordType
from app.domain.entities.preferences import Area
from app.domain.entities.program import (
    AdjustmentEntity,
    DayDraft,
    DayEntity,
    DayExerciseEntity,
    NamedDayExerciseEntity,
    ProgramDraft,
    ProgramEntity,
    ProgramSummaryEntity,
    Schedule,
)
from app.domain.entities.workout import WarmupMode
from app.domain.interfaces.program_repository import IProgramRepository
from app.engine.types import Progression, Scheme, Target
from app.infrastructure.models import (
    ExerciseModel,
    ProgramDayModel,
    ProgramExerciseModel,
    ProgramModel,
)


def map_model_to_plan(model: ProgramExerciseModel) -> DayExerciseEntity:
    return DayExerciseEntity(
        exercise_id=model.exercise_id,
        scheme=Scheme(model.scheme),
        sets=model.sets,
        reps_low=model.reps_low,
        reps_high=model.reps_high,
        rest_seconds=model.rest_seconds,
        progression=Progression(model.progression),
        custom=model.custom,
        priority=model.priority,
        superset_group=model.superset_group,
        warmup=None if model.warmup is None else WarmupMode(model.warmup),
    )


def map_model_to_defaults(model: ProgramModel) -> Target:
    return Target(
        scheme=Scheme(model.scheme),
        sets=model.sets,
        reps_low=model.reps_low,
        reps_high=model.reps_high,
        progression=Progression(model.progression),
    )


class ProgramRepository(IProgramRepository):
    def __init__(self, session: AsyncSession, language: str = "ru") -> None:
        self._session = session
        self._language = language

    async def _fill_day(self, day_id: int, day: DayDraft) -> None:
        self._session.add_all(
            ProgramExerciseModel(
                day_id=day_id,
                exercise_id=item.exercise_id,
                position=position,
                scheme=item.scheme,
                sets=item.sets,
                reps_low=item.reps_low,
                reps_high=item.reps_high,
                rest_seconds=item.rest_seconds,
                progression=item.progression,
                custom=item.custom,
                priority=item.priority,
                superset_group=item.superset_group,
                warmup=item.warmup,
            )
            for position, item in enumerate(day.exercises)
        )

    async def list_summaries(self, user_id: int) -> list[ProgramSummaryEntity]:
        statement = (
            select(ProgramModel, func.count(ProgramDayModel.id))
            .outerjoin(ProgramDayModel, ProgramDayModel.program_id == ProgramModel.id)
            .where(ProgramModel.user_id == user_id)
            .group_by(ProgramModel.id)
            .order_by(ProgramModel.id)
        )
        return [
            ProgramSummaryEntity(model.id, model.name, model.is_active, days)
            for model, days in await self._session.execute(statement)
        ]

    async def get(self, program_id: int, user_id: int) -> ProgramEntity | None:
        statement = select(ProgramModel).where(
            ProgramModel.id == program_id, ProgramModel.user_id == user_id
        )
        program = await self._session.scalar(statement)
        if program is None:
            return None
        days = await self._session.scalars(
            select(ProgramDayModel)
            .where(ProgramDayModel.program_id == program_id)
            .order_by(ProgramDayModel.position, ProgramDayModel.id)
        )
        items = await self._session.execute(
            select(
                ProgramExerciseModel,
                (
                    func.coalesce(ExerciseModel.name_en, ExerciseModel.name_ru)
                    if self._language == "en"
                    else ExerciseModel.name_ru
                ),
                ExerciseModel.slug,
                ExerciseModel.record_type,
            )
            .join(ExerciseModel, ExerciseModel.id == ProgramExerciseModel.exercise_id)
            .join(ProgramDayModel, ProgramDayModel.id == ProgramExerciseModel.day_id)
            .where(ProgramDayModel.program_id == program_id)
            .order_by(ProgramExerciseModel.position, ProgramExerciseModel.id)
        )
        by_day: dict[int, list[NamedDayExerciseEntity]] = {}
        for model, name, slug, record_type in items:
            named = NamedDayExerciseEntity(
                name, map_model_to_plan(model), slug, RecordType(record_type)
            )
            by_day.setdefault(model.day_id, []).append(named)
        return ProgramEntity(
            id=program.id,
            user_id=program.user_id,
            name=program.name,
            schedule=Schedule(program.schedule),
            is_active=program.is_active,
            created_on=program.created_at.date(),
            defaults=map_model_to_defaults(program),
            adjustments=tuple(
                AdjustmentEntity(
                    day=row["day"],
                    area=Area(row["area"]) if row.get("area") else None,
                    excluded=row["excluded"],
                    removed=row["removed"],
                    added=row["added"],
                    reason=row.get("reason", "area"),
                    muscle=Muscle(row["muscle"]) if row.get("muscle") else None,
                )
                for row in program.adjustments or ()
            ),
            days=tuple(
                DayEntity(
                    id=day.id,
                    name=day.name,
                    weekdays=tuple(day.weekdays),
                    exercises=tuple(by_day.get(day.id, [])),
                )
                for day in days
            ),
        )

    async def create(self, user_id: int, draft: ProgramDraft) -> int:
        has_program = await self._session.scalar(
            select(exists().where(ProgramModel.user_id == user_id))
        )
        program = ProgramModel(
            user_id=user_id,
            name=draft.name,
            schedule=draft.schedule,
            is_active=not has_program,
        )  # the defaults are written by replace() below
        self._session.add(program)
        await self._session.flush()
        await self.replace(program.id, draft)
        return program.id

    async def replace(self, program_id: int, draft: ProgramDraft) -> None:
        # The row lock makes parallel saves of one program wait for each other.
        await self._session.execute(
            update(ProgramModel)
            .where(ProgramModel.id == program_id)
            .values(name=draft.name, schedule=draft.schedule, **asdict(draft.defaults))
        )
        stored = {
            day.id: day
            for day in await self._session.scalars(
                select(ProgramDayModel).where(ProgramDayModel.program_id == program_id)
            )
        }
        kept: set[int] = set()
        for position, day in enumerate(draft.days):
            model = stored.get(day.id) if day.id is not None and day.id not in kept else None
            if model is None:
                model = ProgramDayModel(program_id=program_id)
                self._session.add(model)
            model.position = position
            model.name = day.name
            model.weekdays = list(day.weekdays)
            await self._session.flush()
            kept.add(model.id)
            await self._session.execute(
                delete(ProgramExerciseModel).where(ProgramExerciseModel.day_id == model.id)
            )
            await self._fill_day(model.id, day)
        await self._session.execute(
            delete(ProgramDayModel).where(
                ProgramDayModel.program_id == program_id, ProgramDayModel.id.not_in(kept)
            )
        )

    async def activate(self, program_id: int, user_id: int) -> None:
        # One statement, so parallel calls cannot leave two programs active.
        await self._session.execute(
            update(ProgramModel)
            .where(ProgramModel.user_id == user_id)
            .values(is_active=ProgramModel.id == program_id)
        )

    async def set_adjustments(
        self, program_id: int, adjustments: tuple[AdjustmentEntity, ...]
    ) -> None:
        await self._session.execute(
            update(ProgramModel)
            .where(ProgramModel.id == program_id)
            .values(
                adjustments=[
                    {
                        **asdict(a),
                        "area": a.area.value if a.area else None,
                        "muscle": a.muscle.value if a.muscle else None,
                    }
                    for a in adjustments
                ]
            )
        )

    async def delete(self, program_id: int) -> None:
        await self._session.execute(delete(ProgramModel).where(ProgramModel.id == program_id))

    async def find_plans(
        self, user_id: int, exercise_id: int
    ) -> list[tuple[int, DayExerciseEntity]]:
        statement = (
            select(ProgramExerciseModel)
            .join(ProgramDayModel, ProgramDayModel.id == ProgramExerciseModel.day_id)
            .join(ProgramModel, ProgramModel.id == ProgramDayModel.program_id)
            .where(
                ProgramModel.user_id == user_id,
                ProgramModel.is_active,
                ProgramExerciseModel.exercise_id == exercise_id,
            )
            .order_by(ProgramDayModel.position, ProgramExerciseModel.position)
        )
        models = await self._session.scalars(statement)
        return [(model.day_id, map_model_to_plan(model)) for model in models]

    async def set_planned(self, user_id: int, exercise_id: int, sets: int, reps: int | None) -> int:
        values: dict[str, object] = {"sets": sets, "custom": True}
        if reps is not None:
            values |= {"reps_low": reps, "reps_high": reps, "progression": Progression.EVERY}
        days = (
            select(ProgramDayModel.id)
            .join(ProgramModel, ProgramModel.id == ProgramDayModel.program_id)
            .where(ProgramModel.user_id == user_id, ProgramModel.is_active)
        )
        statement = (
            update(ProgramExerciseModel)
            .where(
                ProgramExerciseModel.exercise_id == exercise_id,
                ProgramExerciseModel.day_id.in_(days),
            )
            .values(values)
            .returning(ProgramExerciseModel.id)
        )
        return len((await self._session.scalars(statement)).all())

    async def set_day_warmup(
        self, user_id: int, day_id: int, exercise_id: int, mode: WarmupMode | None
    ) -> None:
        mine = (
            select(ProgramDayModel.id)
            .join(ProgramModel, ProgramModel.id == ProgramDayModel.program_id)
            .where(ProgramDayModel.id == day_id, ProgramModel.user_id == user_id)
        )
        await self._session.execute(
            update(ProgramExerciseModel)
            .where(
                ProgramExerciseModel.exercise_id == exercise_id,
                ProgramExerciseModel.day_id.in_(mine),
            )
            .values(warmup=mode)
        )

    async def get_active_defaults(self, user_id: int) -> Target | None:
        statement = select(ProgramModel).where(
            ProgramModel.user_id == user_id, ProgramModel.is_active
        )
        model = await self._session.scalar(statement)
        return None if model is None else map_model_to_defaults(model)

    async def get_day(self, day_id: int, user_id: int) -> DayEntity | None:
        statement = (
            select(ProgramModel.id)
            .join(ProgramDayModel, ProgramDayModel.program_id == ProgramModel.id)
            .where(ProgramDayModel.id == day_id, ProgramModel.user_id == user_id)
        )
        program_id = await self._session.scalar(statement)
        if program_id is None:
            return None
        program = await self.get(program_id, user_id)
        assert program is not None
        return next(day for day in program.days if day.id == day_id)

    async def uses_exercise(self, user_id: int, exercise_id: int) -> bool:
        statement = select(
            exists()
            .where(ProgramExerciseModel.exercise_id == exercise_id)
            .where(ProgramExerciseModel.day_id == ProgramDayModel.id)
            .where(ProgramDayModel.program_id == ProgramModel.id)
            .where(ProgramModel.user_id == user_id)
        )
        return bool(await self._session.scalar(statement))
