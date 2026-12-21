from pydantic import BaseModel

from app.domain.entities.start_path import (
    IconState,
    Milestone,
    StartPath,
    StepId,
    StepState,
)


class PathStepData(BaseModel):
    id: StepId
    milestone: Milestone
    state: StepState


class PathResponse(BaseModel):
    steps: list[PathStepData]
    done: int
    total: int
    next_id: StepId | None
    milestones_done: list[Milestone]
    news: list[StepId]
    celebrate: Milestone | None
    intro: bool
    finished: bool
    own_workouts: int
    workouts_to_review: int


class PathStepRequest(BaseModel):
    step: StepId


class PathIconRequest(BaseModel):
    state: IconState


class PathAckRequest(BaseModel):
    news: list[StepId] = []
    celebrated: list[Milestone] = []


def map_path_to_response(path: StartPath) -> PathResponse:
    return PathResponse.model_validate(path, from_attributes=True)
