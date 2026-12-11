from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.today import (
    HistoryItemData,
    TodayResponse,
    map_item_to_history,
    map_today_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity
from app.engine.types import BreakReason

router = APIRouter(tags=["today"])


@router.get("/today", response_model=TodayResponse)
async def get_today(
    today: date,
    day_id: int | None = None,
    break_reason: BreakReason | None = None,
    minutes: int | None = Query(None, ge=10, le=300),
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> TodayResponse:
    result = await container.get_today().execute(
        user.id, today, day_id, break_reason, datetime.now(UTC), minutes
    )
    return map_today_to_response(result)


@router.get("/history", response_model=list[HistoryItemData])
async def get_history(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> list[HistoryItemData]:
    items = await container.list_history().execute(user.id, datetime.now(UTC))
    return [map_item_to_history(item) for item in items]
