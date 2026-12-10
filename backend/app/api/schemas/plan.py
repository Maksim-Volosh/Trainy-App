from datetime import date

from pydantic import BaseModel

from app.domain.entities.plan import PlanChangeEntity, PlannedWorkoutEntity
from app.engine.types import BreakReason


class PlanChangeRequest(BaseModel):
    day_id: int
    original_date: date
    moved_to: date | None  # null skips the workout
    reason: BreakReason | None = None


class PlannedWorkoutData(BaseModel):
    on: date
    day_id: int
    day_name: str
    original_date: date


def map_request_to_change(request: PlanChangeRequest) -> PlanChangeEntity:
    return PlanChangeEntity(**request.model_dump())


def map_planned_to_data(planned: PlannedWorkoutEntity) -> PlannedWorkoutData:
    return PlannedWorkoutData(
        on=planned.on,
        day_id=planned.day_id,
        day_name=planned.day_name,
        original_date=planned.original_date,
    )
