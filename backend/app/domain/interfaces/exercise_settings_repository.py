from abc import ABC, abstractmethod

from app.domain.entities.exercise import ExerciseSettingsEntity


class IExerciseSettingsRepository(ABC):
    @abstractmethod
    async def get(self, user_id: int, exercise_id: int) -> ExerciseSettingsEntity | None: ...

    @abstractmethod
    async def save(
        self, user_id: int, exercise_id: int, settings: ExerciseSettingsEntity
    ) -> None: ...
