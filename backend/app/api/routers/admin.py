from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.admin import (
    AccessRequestData,
    AdminStatsResponse,
    EvenTargetsRequest,
    PersonData,
    PersonDetailResponse,
    SurveyResponse,
    map_detail,
    map_person,
    map_request,
    map_stats,
    map_survey,
)
from app.api.schemas.feedback import AdminOverviewResponse, map_overview_to_response
from app.api.schemas.user import ErrorResponse
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity
from app.domain.exceptions import AccessDeniedError

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/overview",
    response_model=AdminOverviewResponse,
    responses={403: {"model": ErrorResponse}},
)
async def get_overview(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> AdminOverviewResponse:
    overview = await container.get_admin_overview().execute(user.telegram_id, datetime.now(UTC))
    return map_overview_to_response(overview)


@router.get("/stats", response_model=AdminStatsResponse, responses={403: {"model": ErrorResponse}})
async def get_stats(
    days: int = Query(30, ge=1),
    without_me: bool = True,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> AdminStatsResponse:
    stats = await container.get_admin_stats().stats(
        user.telegram_id, datetime.now(UTC), days, without_me
    )
    return map_stats(stats)


@router.get("/people", response_model=list[PersonData], responses={403: {"model": ErrorResponse}})
async def get_people(
    without_me: bool = True,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[PersonData]:
    people = await container.get_admin_stats().people(
        user.telegram_id, datetime.now(UTC), without_me
    )
    return [map_person(p) for p in people]


@router.get(
    "/people/{user_id}",
    response_model=PersonDetailResponse,
    responses={403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_person(
    user_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> PersonDetailResponse:
    detail = await container.get_admin_stats().person(user.telegram_id, datetime.now(UTC), user_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="no such user")
    return map_detail(detail)


@router.get(
    "/access-requests",
    response_model=list[AccessRequestData],
    responses={403: {"model": ErrorResponse}},
)
async def get_access_requests(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[AccessRequestData]:
    rows = await container.get_admin_stats().access_requests(user.telegram_id, 30)
    return [map_request(r) for r in rows]


@router.get("/survey", response_model=SurveyResponse, responses={403: {"model": ErrorResponse}})
async def get_survey(
    without_me: bool = True,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> SurveyResponse:
    overview = await container.get_admin_stats().survey(user.telegram_id, without_me, 30)
    return map_survey(overview)


@router.put(
    "/even-targets",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={403: {"model": ErrorResponse}},
)
async def set_even_targets(
    data: EvenTargetsRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    """The admin's own switch: even targets are on trial."""
    if not container.get_admin_overview().is_admin(user.telegram_id):
        raise AccessDeniedError
    await container.manage_preferences().set_even_targets(user.id, data.on)
