from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.engine.types import Progression, Scheme, Target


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
    progression: Progression
    custom: bool  # keeps its own target when the program's defaults change
    priority: bool | None = None  # kept when time is short; None decides by itself
    superset_group: int | None = None  # the same number for the two of a pair


@dataclass(frozen=True)
class NamedDayExerciseEntity:
    """A day exercise as it is read back, with the name to show."""

    name: str
    plan: DayExerciseEntity
    slug: str | None = None  # of a library exercise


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
    defaults: Target  # of every exercise that has no settings of its own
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
    created_on: date
    defaults: Target
    days: tuple[DayEntity, ...]


@dataclass(frozen=True)
class ProgramSummaryEntity:
    id: int
    name: str
    is_active: bool
    days: int
