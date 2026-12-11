from datetime import date

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.progress import ProgressResponse, map_overview_to_response
from app.application.use_cases.get_progress import Scope
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["progress"])


@router.get("/progress", response_model=ProgressResponse)
async def get_progress(
    today: date | None = None,
    scope: Scope = "stage",
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ProgressResponse:
    overview = await container.get_progress().execute(user.id, today or date.today(), scope)
    return map_overview_to_response(overview)
