from abc import ABC, abstractmethod

from app.domain.entities.exercise import ExerciseSettingsEntity


class IExerciseSettingsRepository(ABC):
    @abstractmethod
    async def get(self, user_id: int, exercise_id: int) -> ExerciseSettingsEntity | None: ...

    @abstractmethod
    async def save(self, user_id: int, exercise_id: int, settings: ExerciseSettingsEntity) -> None:
        """Everything the settings form has; range_kept is left as it was."""

    @abstractmethod
    async def keep_range(self, user_id: int, exercise_id: int) -> None:
        """The user keeps the planned range instead of another style."""

    @abstractmethod
    async def set_even_targets(self, user_id: int, exercise_id: int, on: bool) -> None: ...
