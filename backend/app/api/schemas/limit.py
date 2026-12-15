from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.domain.entities.limit import LimitEntity
from app.domain.entities.preferences import Area

# The keys of the notes about the shoulder; the texts live in the frontend.
CautionNote = Literal[
    "raise",
    "bench",
    "overhead",
    "upright_row",
    "elbow_curl",
    "elbow_extension",
    "wrist_press",
    "wrist_curl",
    "knee_squat",
    "knee_extension",
    "back_hinge",
    "back_row",
    "back_squat",
]


class PainData(BaseModel):
    id: int
    area: Area
    since: date


class NewLimitRequest(BaseModel):
    area: Area
    exercise_id: int | None = None
    workout_id: int | None = None
    today: date


class LimitAnswerRequest(BaseModel):
    answer: Literal["gone", "still"]
    today: date


class LimitData(BaseModel):
    id: int
    area: Area
    exercise_id: int | None
    exercise_name: str | None
    since: date


def map_to_pain(limit: LimitEntity | None) -> PainData | None:
    return None if limit is None else PainData(id=limit.id, area=limit.area, since=limit.started_on)


def map_limit_to_response(limit: LimitEntity, names: dict[int, str]) -> LimitData:
    return LimitData(
        id=limit.id,
        area=limit.area,
        exercise_id=limit.exercise_id,
        exercise_name=names.get(limit.exercise_id) if limit.exercise_id else None,
        since=limit.started_on,
    )
