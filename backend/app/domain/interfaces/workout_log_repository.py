from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities.preferences import Area
from app.domain.entities.workout import (
    Hardship,
    NewWorkoutEntity,
    NewWorkoutExerciseEntity,
    RestEntity,
    SetValues,
    TrimEntity,
    WarmupMode,
    WorkoutDetails,
    WorkoutEntity,
)


class IWorkoutLogRepository(ABC):
    """Whole workouts with their exercises and sets."""

    @abstractmethod
    async def list_all(self, user_id: int) -> list[WorkoutEntity]:
        """Every workout of the user, oldest first."""

    @abstractmethod
    async def get(self, workout_id: int, user_id: int) -> WorkoutEntity | None: ...

    @abstractmethod
    async def active(self, user_id: int) -> WorkoutEntity | None: ...

    @abstractmethod
    async def create(self, workout: NewWorkoutEntity) -> int: ...

    @abstractmethod
    async def save_details(self, workout_id: int, details: WorkoutDetails) -> None: ...

    @abstractmethod
    async def save_trim(self, workout_id: int, trim: TrimEntity) -> None: ...

    @abstractmethod
    async def finish(self, workout_id: int, finished_at: datetime) -> None: ...

    @abstractmethod
    async def delete(self, workout_id: int) -> None: ...

    @abstractmethod
    async def add_exercise(
        self, workout_id: int, exercise: NewWorkoutExerciseEntity, position: int
    ) -> None:
        """Put the exercise at the position, moving the later ones down."""

    @abstractmethod
    async def replace_exercise(
        self, workout_exercise_id: int, exercise: NewWorkoutExerciseEntity
    ) -> None: ...

    @abstractmethod
    async def remove_exercise(self, workout_exercise_id: int) -> None: ...

    @abstractmethod
    async def reorder(self, workout_id: int, workout_exercise_ids: list[int]) -> None: ...

    @abstractmethod
    async def set_exercise_rest(self, workout_exercise_id: int, seconds: int) -> None: ...

    @abstractmethod
    async def set_warmup(self, workout_exercise_id: int, mode: WarmupMode | None) -> None: ...

    @abstractmethod
    async def add_set(
        self, workout_exercise_id: int, values: SetValues, client_key: str, done_at: datetime
    ) -> None: ...

    @abstractmethod
    async def update_set(self, set_id: int, values: SetValues) -> None: ...

    @abstractmethod
    async def delete_set(self, set_id: int) -> None: ...

    @abstractmethod
    async def reorder_sets(self, workout_exercise_id: int, set_ids: list[int]) -> None: ...

    @abstractmethod
    async def set_rest(self, workout_id: int, rest: RestEntity | None) -> None: ...

    @abstractmethod
    async def mark_pain(self, workout_exercise_id: int, area: Area) -> None: ...

    @abstractmethod
    async def set_superset(self, workout_exercise_ids: list[int], group: int | None) -> None: ...

    @abstractmethod
    async def set_hardship(self, workout_exercise_id: int, reason: Hardship) -> None: ...

    @abstractmethod
    async def set_planned_sets(self, workout_exercise_id: int, sets: int) -> None:
        """How many working sets this workout aims at; the program is not touched."""
