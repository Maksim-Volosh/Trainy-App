from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


@dataclass(frozen=True)
class FileSet:
    """One line of an imported file."""

    performed_on: date
    exercise_name: str
    category: str
    weight_kg: Decimal
    reps: int
    comment: str | None


@dataclass(frozen=True)
class ParsedFile:
    sets: tuple[FileSet, ...]
    skipped_lines: int  # cardio and other lines without repetitions


@dataclass(frozen=True)
class NewImportEntity:
    user_id: int
    filename: str
    content: str


@dataclass(frozen=True)
class ImportEntity:
    id: int
    user_id: int
    filename: str
    content: str
    mapping: dict[str, int] | None  # None until the import is applied


class MatchConfidence(StrEnum):
    EXACT = "exact"
    GUESS = "guess"
    NONE = "none"


@dataclass(frozen=True)
class ExerciseMatch:
    name: str
    sets: int
    exercise_id: int | None
    confidence: MatchConfidence


@dataclass(frozen=True)
class ImportPreview:
    id: int
    filename: str
    workouts: int
    sets: int
    skipped_lines: int
    first_day: date
    last_day: date
    matches: tuple[ExerciseMatch, ...]


@dataclass(frozen=True)
class ImportReport:
    added_workouts: int
    added_sets: int
    duplicate_sets: int
    created_exercises: int
