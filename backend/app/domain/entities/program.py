from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.domain.entities.exercise import Muscle, RecordType
from app.domain.entities.preferences import Area
from app.domain.entities.workout import WarmupMode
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
    warmup: WarmupMode | None = None  # None: the full warm-up


@dataclass(frozen=True)
class NamedDayExerciseEntity:
    """A day exercise as it is read back, with the name to show."""

    name: str
    plan: DayExerciseEntity
    slug: str | None = None  # of a library exercise
    record_type: RecordType = RecordType.WEIGHTED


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
class AdjustmentEntity:
    """What was changed in a made program and why.

    By default an exercise left out because of an area and what took its place; with `reason`
    "added" an exercise added for a muscle that had too few sets, with "time" one taken out
    because the day got longer than the time there is.
    """

    day: str
    area: Area | None
    excluded: bool  # the area is left out entirely; otherwise only spared
    removed: str  # names, as they were when the program was made
    added: str | None
    reason: str = "area"
    muscle: Muscle | None = None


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
    adjustments: tuple[AdjustmentEntity, ...]


@dataclass(frozen=True)
class ProgramSummaryEntity:
    id: int
    name: str
    is_active: bool
    days: int
