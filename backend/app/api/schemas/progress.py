from dataclasses import asdict
from datetime import date

from pydantic import BaseModel

from app.application.use_cases.get_progress import ProgressOverview
from app.domain.entities.exercise import Muscle
from app.engine.progress import Status
from app.engine.reasons import ReasonCode


class ProgressResultResponse(BaseModel):
    weight: float
    reps: int
    performed_on: date


class PriorBestResponse(BaseModel):
    day: date
    weight: float
    reps: int
    regained: bool


class ReasonResponse(BaseModel):
    code: ReasonCode
    count: int | None
    total: int | None
    value: float | None
    muscle: Muscle | None
    day: date | None
    since: date | None


class ExerciseProgressResponse(BaseModel):
    exercise_id: int
    name: str
    status: Status
    since: date | None
    before: ProgressResultResponse | None
    after: ProgressResultResponse
    workouts: int
    prior: PriorBestResponse | None
    reasons: list[ReasonResponse]


class WeekResponse(BaseModel):
    start: date
    workouts: int


class ProgressResponse(BaseModel):
    weeks: list[WeekResponse]
    exercises: list[ExerciseProgressResponse]
    stage_start: date | None
    stage_paused_on: date | None  # the last workout before the pause the stage began after
    reasons: list[ReasonResponse]


def map_overview_to_response(overview: ProgressOverview) -> ProgressResponse:
    return ProgressResponse.model_validate(asdict(overview))
