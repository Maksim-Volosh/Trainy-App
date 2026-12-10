from abc import ABC, abstractmethod
from datetime import date

from app.domain.entities.exercise import Muscle
from app.domain.entities.workout import HistoryEntry, NewImportedSetEntity


class IWorkoutRepository(ABC):
    @abstractmethod
    async def lock_user(self, user_id: int) -> None:
        """Make other writers of this user's workouts wait until the transaction ends."""

    @abstractmethod
    async def existing_import_keys(self, keys: list[str]) -> set[str]: ...

    @abstractmethod
    async def add_imported_sets(self, user_id: int, sets: list[NewImportedSetEntity]) -> int:
        """Store the sets, one workout per day; return how many workouts are new."""

    @abstractmethod
    async def used_exercise_ids(self, user_id: int) -> set[int]: ...

    @abstractmethod
    async def history(
        self, user_id: int, exercise_id: int, limit: int | None
    ) -> list[HistoryEntry]:
        """The latest workouts with the exercise, newest first; all of them without a limit."""

    @abstractmethod
    async def days_loading(self, user_id: int, muscles: tuple[Muscle, ...]) -> list[date]:
        """Sorted days with an exercise for any of the muscles; every workout day without them."""
