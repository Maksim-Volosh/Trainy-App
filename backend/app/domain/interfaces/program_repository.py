from abc import ABC, abstractmethod

from app.domain.entities.program import (
    AdjustmentEntity,
    DayEntity,
    DayExerciseEntity,
    ProgramDraft,
    ProgramEntity,
    ProgramSummaryEntity,
)
from app.domain.entities.workout import WarmupMode
from app.engine.types import Target


class IProgramRepository(ABC):
    @abstractmethod
    async def list_summaries(self, user_id: int) -> list[ProgramSummaryEntity]: ...

    @abstractmethod
    async def get(self, program_id: int, user_id: int) -> ProgramEntity | None: ...

    @abstractmethod
    async def create(self, user_id: int, draft: ProgramDraft) -> int:
        """The first program of a user becomes active."""

    @abstractmethod
    async def replace(self, program_id: int, draft: ProgramDraft) -> None:
        """Keep the days that have an ID of this program, add the rest, drop the missing."""

    @abstractmethod
    async def activate(self, program_id: int, user_id: int) -> None: ...

    @abstractmethod
    async def set_adjustments(
        self, program_id: int, adjustments: tuple[AdjustmentEntity, ...]
    ) -> None: ...

    @abstractmethod
    async def delete(self, program_id: int) -> None: ...

    @abstractmethod
    async def find_plans(
        self, user_id: int, exercise_id: int
    ) -> list[tuple[int, DayExerciseEntity]]:
        """How each day of the active program wants the exercise done, as (day ID, target)."""

    @abstractmethod
    async def set_planned(self, user_id: int, exercise_id: int, sets: int, reps: int | None) -> int:
        """Sets the number of sets of the exercise on every day of the active program, and
        with reps a fixed number of them that grows the weight every time; returns how many
        days have it."""

    @abstractmethod
    async def set_day_warmup(
        self, user_id: int, day_id: int, exercise_id: int, mode: WarmupMode | None
    ) -> None:
        """The warm-up of the exercise on one day of a program of the user."""

    @abstractmethod
    async def get_active_defaults(self, user_id: int) -> Target | None:
        """The target the active program gives its exercises; None without an active program."""

    @abstractmethod
    async def get_day(self, day_id: int, user_id: int) -> DayEntity | None: ...

    @abstractmethod
    async def uses_exercise(self, user_id: int, exercise_id: int) -> bool: ...
