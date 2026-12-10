from datetime import date, timedelta

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.plan import (
    PlanChangeRequest,
    PlannedWorkoutData,
    map_planned_to_data,
    map_request_to_change,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/plan", tags=["plan"])

_LONGEST = timedelta(days=62)  # two months of a calendar


@router.get("", response_model=list[PlannedWorkoutData])
async def get_plan(
    start: date,
    end: date,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[PlannedWorkoutData]:
    end = min(end, start + _LONGEST)
    planned = await container.manage_plan().list_planned(user.id, start, end)
    return [map_planned_to_data(item) for item in planned]


@router.put("", status_code=status.HTTP_204_NO_CONTENT)
async def change_plan(
    request: PlanChangeRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_plan().change(user.id, map_request_to_change(request))
