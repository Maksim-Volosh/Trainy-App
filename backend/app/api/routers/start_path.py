from datetime import date

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.start_path import (
    PathAckRequest,
    PathIconRequest,
    PathResponse,
    PathStepRequest,
    map_path_to_response,
)
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/me/path", tags=["path"])


@router.get("", response_model=PathResponse | None)
async def get_path(
    today: date,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> PathResponse | None:
    path = await container.get_start_path().execute(user.id, today)
    return None if path is None else map_path_to_response(path)


@router.post("/skip", status_code=status.HTTP_204_NO_CONTENT)
async def skip_step(
    data: PathStepRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_start_path().skip(user.id, data.step)


@router.post("/unskip", status_code=status.HTTP_204_NO_CONTENT)
async def unskip_step(
    data: PathStepRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_start_path().unskip(user.id, data.step)


@router.post("/hide", status_code=status.HTTP_204_NO_CONTENT)
async def hide_path(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_start_path().hide(user.id)


@router.post("/history-none", status_code=status.HTTP_204_NO_CONTENT)
async def start_from_zero(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_start_path().start_from_zero(user.id)


@router.post("/icon", status_code=status.HTTP_204_NO_CONTENT)
async def set_icon(
    data: PathIconRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_start_path().set_icon(user.id, data.state)


@router.post("/ack", status_code=status.HTTP_204_NO_CONTENT)
async def acknowledge(
    data: PathAckRequest,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.manage_start_path().acknowledge(user.id, data.news, data.celebrated)
