from app.domain.entities.exercise import ExerciseSettingsEntity
from app.domain.exceptions import ExerciseNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.exercise_settings_repository import IExerciseSettingsRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork


class SaveExerciseSettings:
    def __init__(
        self,
        exercises: IExerciseRepository,
        settings: IExerciseSettingsRepository,
        uow: IUnitOfWork,
    ) -> None:
        self._exercises = exercises
        self._settings = settings
        self._uow = uow

    async def execute(
        self, user_id: int, exercise_id: int, settings: ExerciseSettingsEntity
    ) -> None:
        if await self._exercises.get_visible(exercise_id, user_id) is None:
            raise ExerciseNotFoundError
        await self._settings.save(user_id, exercise_id, settings)
        await self._uow.commit()

    async def keep_range(self, user_id: int, exercise_id: int) -> None:
        if await self._exercises.get_visible(exercise_id, user_id) is None:
            raise ExerciseNotFoundError
        await self._settings.keep_range(user_id, exercise_id)
        await self._uow.commit()

    async def set_even_targets(self, user_id: int, exercise_id: int, on: bool) -> None:
        if await self._exercises.get_visible(exercise_id, user_id) is None:
            raise ExerciseNotFoundError
        await self._settings.set_even_targets(user_id, exercise_id, on)
        await self._uow.commit()
