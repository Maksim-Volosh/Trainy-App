from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.feedback import AdminOverviewResponse, map_overview_to_response
from app.api.schemas.user import ErrorResponse
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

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
