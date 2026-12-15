from datetime import date

from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.progress import (
    HistoryInsightsResponse,
    MuscleProgressResponse,
    ProgressResponse,
    map_history_insights_to_response,
    map_muscle_progress_to_response,
    map_overview_to_response,
)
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


@router.get("/progress/muscles", response_model=MuscleProgressResponse)
async def get_muscle_progress(
    today: date | None = None,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> MuscleProgressResponse:
    progress = await container.get_muscle_progress().execute(user.id, today or date.today())
    return map_muscle_progress_to_response(progress)


@router.get("/progress/history", response_model=HistoryInsightsResponse | None)
async def get_history_insights(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> HistoryInsightsResponse | None:
    found = await container.get_history_insights().execute(user.id)
    return None if found is None else map_history_insights_to_response(found)
