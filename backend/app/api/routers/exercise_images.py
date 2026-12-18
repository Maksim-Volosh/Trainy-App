from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.api.dependencies import get_container, get_current_user
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(tags=["exercise-images"])

_JPEG = b"\xff\xd8\xff"


@router.put("/exercises/{exercise_id}/image", status_code=status.HTTP_204_NO_CONTENT)
async def set_exercise_image(
    exercise_id: int,
    request: Request,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    """The body is the JPEG itself, already made small by the app."""
    limit = container.exercise_image_max_bytes()
    image = await request.body()
    if not image.startswith(_JPEG) or len(image) > limit:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "not a small jpeg")
    await container.set_exercise_image().execute(user.id, exercise_id, image)


@router.delete("/exercises/{exercise_id}/image", status_code=status.HTTP_204_NO_CONTENT)
async def remove_exercise_image(
    exercise_id: int,
    user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> None:
    await container.set_exercise_image().execute(user.id, exercise_id, None)


@router.get("/exercise-images/{token}.jpg", include_in_schema=False)
async def get_exercise_image(
    token: str, container: RequestContainer = Depends(get_container)
) -> Response:
    """Open on purpose, like a plain <img>: the token is the secret."""
    image = container.exercise_image_store().read(token)
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return Response(
        image,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )
