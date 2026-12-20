from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_container, get_current_user
from app.api.schemas.feedback import EventData, FeedbackData
from app.api.schemas.user import ConsentData, ErrorResponse, UserResponse, map_user_to_response
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["user"])


@router.get(
    "/me",
    response_model=UserResponse,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def get_me(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> UserResponse:
    is_admin = container.get_admin_overview().is_admin(user.telegram_id)
    return map_user_to_response(user, is_admin)


@router.post(
    "/me/consent",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={422: {"model": ErrorResponse}},
)
async def accept_consent(
    data: ConsentData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.accept_consent().execute(
        user.id,
        data.version,
        {"terms": data.terms, "privacy": data.privacy, "health": data.health, "age": data.age},
    )


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.delete_account().execute(user.id)


@router.post(
    "/me/feedback",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={422: {"model": ErrorResponse}},
)
async def send_feedback(
    data: FeedbackData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.submit_feedback().execute(user.id, data.kind, data.text, data.app_version)


@router.post("/me/events", status_code=status.HTTP_204_NO_CONTENT)
async def record_event(
    data: EventData,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.record_event().execute(user.id, data.name, data.detail)
