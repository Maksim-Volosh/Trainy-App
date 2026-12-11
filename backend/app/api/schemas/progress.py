from dataclasses import asdict
from datetime import date

from pydantic import BaseModel

from app.application.use_cases.get_progress import ProgressOverview
from app.engine.progress import Status


class ProgressResultResponse(BaseModel):
    weight: float
    reps: int
    performed_on: date
    more_reps: list[int]


class ExerciseProgressResponse(BaseModel):
    exercise_id: int
    name: str
    status: Status
    before: ProgressResultResponse | None
    after: ProgressResultResponse


class WeekResponse(BaseModel):
    start: date
    workouts: int


class ProgressResponse(BaseModel):
    weeks: list[WeekResponse]
    exercises: list[ExerciseProgressResponse]


def map_overview_to_response(overview: ProgressOverview) -> ProgressResponse:
    return ProgressResponse.model_validate(asdict(overview))
