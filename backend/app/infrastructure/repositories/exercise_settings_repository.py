from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import ExerciseSettingsEntity, WeightType
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.infrastructure.models import ExerciseSettingsModel


def map_model_to_entity(model: ExerciseSettingsModel) -> ExerciseSettingsEntity:
    return ExerciseSettingsEntity(
        step=model.step,
        rest_seconds=model.rest_seconds,
        weight_type=None if model.weight_type is None else WeightType(model.weight_type),
        note=model.note,
        last_set_rest=model.last_set_rest,
        range_kept=model.range_kept,
        even_targets=model.even_targets,
    )


class ExerciseSettingsRepository(IExerciseSettingsRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: int, exercise_id: int) -> ExerciseSettingsEntity | None:
        statement = select(ExerciseSettingsModel).where(
            ExerciseSettingsModel.user_id == user_id,
            ExerciseSettingsModel.exercise_id == exercise_id,
        )
        model = await self._session.scalar(statement)
        return None if model is None else map_model_to_entity(model)

    async def save(self, user_id: int, exercise_id: int, settings: ExerciseSettingsEntity) -> None:
        values = asdict(settings)
        del values["range_kept"]  # an answer of its own, see keep_range
        if values["even_targets"] is None:
            del values["even_targets"]  # a form that does not know it leaves it as it was
        statement = (
            insert(ExerciseSettingsModel)
            .values(user_id=user_id, exercise_id=exercise_id, **values)
            .on_conflict_do_update(
                index_elements=[
                    ExerciseSettingsModel.user_id,
                    ExerciseSettingsModel.exercise_id,
                ],
                set_=values,
            )
        )
        await self._session.execute(statement)

    async def keep_range(self, user_id: int, exercise_id: int) -> None:
        statement = (
            insert(ExerciseSettingsModel)
            .values(user_id=user_id, exercise_id=exercise_id, range_kept=True)
            .on_conflict_do_update(
                index_elements=[
                    ExerciseSettingsModel.user_id,
                    ExerciseSettingsModel.exercise_id,
                ],
                set_={"range_kept": True},
            )
        )
        await self._session.execute(statement)

    async def set_even_targets(self, user_id: int, exercise_id: int, on: bool) -> None:
        statement = (
            insert(ExerciseSettingsModel)
            .values(user_id=user_id, exercise_id=exercise_id, even_targets=on)
            .on_conflict_do_update(
                index_elements=[
                    ExerciseSettingsModel.user_id,
                    ExerciseSettingsModel.exercise_id,
                ],
                set_={"even_targets": on},
            )
        )
        await self._session.execute(statement)
