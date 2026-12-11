from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.limit import (
    LimitAnswerRequest,
    LimitData,
    NewLimitRequest,
    map_limit_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["limits"])


@router.get("/limits", response_model=list[LimitData])
async def list_limits(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[LimitData]:
    limits, names = await container.manage_limits().active(user.id)
    return [map_limit_to_response(limit, names) for limit in limits]


@router.post("/limits", status_code=status.HTTP_204_NO_CONTENT)
async def report_pain(
    request: NewLimitRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_limits().report(
        user.id, request.area, request.exercise_id, request.workout_id, request.today
    )


@router.post("/limits/{limit_id}/answer", status_code=status.HTTP_204_NO_CONTENT)
async def answer_limit(
    limit_id: int,
    request: LimitAnswerRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_limits().answer(
        user.id, limit_id, request.answer == "gone", request.today
    )
