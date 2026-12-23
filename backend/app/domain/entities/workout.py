from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from app.domain.entities.preferences import Area
from app.engine.types import BreakReason, Progression, Scheme


class WorkoutSource(StrEnum):
    PROGRAM = "program"
    EMPTY = "empty"
    IMPORT = "import"


class WarmupMode(StrEnum):
    """What the owner chose for the warm-up of one exercise; None is the full warm-up."""

    ONE = "one"  # a single set, the one closest to the working weight
    NONE = "none"


class SetType(StrEnum):
    WORK = "work"
    WARMUP = "warmup"
    DROP = "drop"
    FAILURE = "failure"


@dataclass(frozen=True)
class NewImportedSetEntity:
    performed_on: date
    exercise_id: int
    weight: Decimal
    reps: int
    note: str | None
    import_key: str  # identifies the line of the source file


@dataclass(frozen=True)
class SetEntity:
    type: SetType
    weight: Decimal
    reps: int
    reps_in_reserve: int | None
    note: str | None
    distance_km: Decimal | None = None
    timed: bool = False  # the reps of the set are seconds (an exercise done by reps or by time)


@dataclass(frozen=True)
class HistoryEntry:
    """Sets of one exercise in one workout, in the order they were done."""

    # None where the sets are a summary the engine judged, not a stored workout.
    workout_id: int | None
    performed_on: date
    sets: tuple[SetEntity, ...]
    imported: bool  # warm-ups are not marked there
    light_week: bool = False


class ReplaceReason(StrEnum):
    BUSY = "busy"
    MISSING = "missing"
    DISCOMFORT = "discomfort"
    PREFERENCE = "preference"


class Hardship(StrEnum):
    """Why a day was hard, or why an exercise was cut short."""

    NO_ENERGY = "no_energy"
    SICK = "sick"
    NO_TIME = "no_time"
    TIME_BUDGET = "time_budget"  # left out by the program to fit the minutes asked
    DISCOMFORT = "discomfort"  # unpleasant, "other"


class FeltEasier(StrEnum):
    YES = "yes"
    NO = "no"
    AS_USUAL = "as_usual"


@dataclass(frozen=True)
class PlanEntity:
    """What a workout aims at for one exercise; None in rest means the default."""

    scheme: Scheme
    sets: int
    reps_low: int
    reps_high: int
    rest_seconds: int | None
    progression: Progression
    warmup: WarmupMode | None = None


@dataclass(frozen=True)
class SetValues:
    type: SetType
    weight: Decimal
    reps: int
    reps_in_reserve: int | None
    note: str | None
    distance_km: Decimal | None = None
    timed: bool = False  # the reps of the set are seconds (an exercise done by reps or by time)


@dataclass(frozen=True)
class LoggedSetEntity:
    id: int
    values: SetValues
    done_at: datetime | None  # None for imported sets
    client_key: str | None


@dataclass(frozen=True)
class WorkoutExerciseEntity:
    id: int
    exercise_id: int
    plan: PlanEntity | None  # None for imported workouts
    replaced_exercise_id: int | None
    replace_reason: ReplaceReason | None
    sets: tuple[LoggedSetEntity, ...]
    pain_area: Area | None = None  # marked in this workout
    superset_group: int | None = None
    hardship: Hardship | None = None


@dataclass(frozen=True)
class RestEntity:
    """The rest running after the last set."""

    ends_at: datetime
    seconds: int
    workout_exercise_id: int


@dataclass(frozen=True)
class RemovedExerciseEntity:
    """Left out for lack of time; the plan is what the program gives."""

    exercise_id: int
    plan: PlanEntity
    reason: Hardship | None = None  # set when the user cut it, not the time budget


@dataclass(frozen=True)
class TrimEntity:
    """What was cut from a workout to fit the time."""

    short_warmup: bool
    removed: tuple[RemovedExerciseEntity, ...]


@dataclass(frozen=True)
class WorkoutEntity:
    id: int
    user_id: int
    performed_on: date
    source: WorkoutSource
    started_at: datetime | None
    finished_at: datetime | None
    program_day_id: int | None
    day_name: str | None
    feeling: int | None
    felt_easier: FeltEasier | None
    note: str | None
    break_reason: BreakReason | None
    rest: RestEntity | None
    exercises: tuple[WorkoutExerciseEntity, ...]
    time_budget: int | None = None  # minutes
    trim: TrimEntity | None = None
    light_week: bool = False

    @property
    def is_active(self) -> bool:
        return self.finished_at is None and self.source != WorkoutSource.IMPORT


@dataclass(frozen=True)
class NewWorkoutExerciseEntity:
    exercise_id: int
    plan: PlanEntity
    replaced_exercise_id: int | None = None
    replace_reason: ReplaceReason | None = None
    superset_group: int | None = None


@dataclass(frozen=True)
class NewWorkoutEntity:
    user_id: int
    performed_on: date
    source: WorkoutSource
    started_at: datetime
    program_day_id: int | None
    day_name: str | None
    break_reason: BreakReason | None
    exercises: tuple[NewWorkoutExerciseEntity, ...]
    time_budget: int | None = None
    trim: TrimEntity | None = None
    light_week: bool = False


@dataclass(frozen=True)
class WorkoutDetails:
    """What the user can change about a workout itself."""

    feeling: int | None
    felt_easier: FeltEasier | None
    note: str | None
    break_reason: BreakReason | None
