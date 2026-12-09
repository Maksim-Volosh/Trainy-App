from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_user
from app.api.schemas.user import ErrorResponse, UserResponse, map_user_to_response
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["user"])


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def get_me(user: UserEntity = Depends(get_current_user)) -> UserResponse:
    return map_user_to_response(user)
