from dataclasses import asdict
from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.domain.entities.imports import ImportPreview, ImportReport, MatchConfidence

MAX_FILE_CHARS = 5_000_000


class ImportRequest(BaseModel):
    filename: Annotated[str, StringConstraints(min_length=1, max_length=255)]
    content: Annotated[str, Field(max_length=MAX_FILE_CHARS)]


class ExerciseMatchData(BaseModel):
    name: str
    sets: int
    exercise_id: int | None
    confidence: MatchConfidence


class ImportPreviewResponse(BaseModel):
    id: int
    filename: str
    workouts: int
    sets: int
    skipped_lines: int
    first_day: date
    last_day: date
    matches: list[ExerciseMatchData]


class ChoiceData(BaseModel):
    name: str
    exercise_id: int | None  # null creates an own exercise with this name


class ApplyImportRequest(BaseModel):
    choices: Annotated[list[ChoiceData], Field(max_length=2000)]


class ImportReportResponse(BaseModel):
    added_workouts: int
    added_sets: int
    duplicate_sets: int
    created_exercises: int


def map_preview_to_response(preview: ImportPreview) -> ImportPreviewResponse:
    return ImportPreviewResponse.model_validate(asdict(preview))


def map_report_to_response(report: ImportReport) -> ImportReportResponse:
    return ImportReportResponse.model_validate(asdict(report))
