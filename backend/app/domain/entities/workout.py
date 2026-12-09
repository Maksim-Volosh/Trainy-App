from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class WorkoutSource(StrEnum):
    PROGRAM = "program"
    EMPTY = "empty"
    IMPORT = "import"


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


@dataclass(frozen=True)
class HistoryEntry:
    """Sets of one exercise in one workout, in the order they were done."""

    performed_on: date
    sets: tuple[SetEntity, ...]
