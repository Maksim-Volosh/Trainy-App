from abc import ABC, abstractmethod

from app.domain.entities.exercise import Equipment, ExerciseEntity, Muscle, NewExerciseEntity


class IExerciseRepository(ABC):
    """Every read is limited to the library plus the user's own exercises."""

    @abstractmethod
    async def search(
        self, user_id: int, query: str, muscle: Muscle | None, equipment: Equipment | None
    ) -> list[ExerciseEntity]: ...

    @abstractmethod
    async def get_visible(self, exercise_id: int, user_id: int) -> ExerciseEntity | None: ...

    @abstractmethod
    async def create_if_absent(self, exercise: NewExerciseEntity) -> ExerciseEntity | None:
        """Return None when the owner already has an exercise with this name."""

    @abstractmethod
    async def update(self, exercise: ExerciseEntity) -> bool:
        """Return False when another exercise of the owner has the new name."""

    @abstractmethod
    async def delete(self, exercise_id: int) -> None: ...

    @abstractmethod
    async def set_images(self, exercise_id: int, images: tuple[str, ...]) -> None: ...

    @abstractmethod
    async def own_images(self, user_id: int) -> list[str]:
        """The pictures of every exercise the user made."""
