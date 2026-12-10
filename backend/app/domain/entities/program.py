from dataclasses import dataclass
from enum import StrEnum

from app.engine.types import Scheme


class Schedule(StrEnum):
    ROTATION = "rotation"
    WEEKDAYS = "weekdays"


@dataclass(frozen=True)
class DayExerciseEntity:
    exercise_id: int
    scheme: Scheme
    sets: int
    reps_low: int
    reps_high: int
    rest_seconds: int | None  # None: the default of the exercise


@dataclass(frozen=True)
class NamedDayExerciseEntity:
    """A day exercise as it is read back, with the name to show."""

    name: str
    plan: DayExerciseEntity


@dataclass(frozen=True)
class DayDraft:
    id: int | None  # None for a day that is not stored yet
    name: str
    weekdays: tuple[int, ...]  # 1 is Monday; used with the weekdays schedule
    exercises: tuple[DayExerciseEntity, ...]


@dataclass(frozen=True)
class ProgramDraft:
    name: str
    schedule: Schedule
    days: tuple[DayDraft, ...]


@dataclass(frozen=True)
class DayEntity:
    id: int
    name: str
    weekdays: tuple[int, ...]
    exercises: tuple[NamedDayExerciseEntity, ...]


@dataclass(frozen=True)
class ProgramEntity:
    id: int
    user_id: int
    name: str
    schedule: Schedule
    is_active: bool
    days: tuple[DayEntity, ...]


@dataclass(frozen=True)
class ProgramSummaryEntity:
    id: int
    name: str
    is_active: bool
    days: int
