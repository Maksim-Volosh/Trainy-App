import base64
import binascii
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, StringConstraints

from app.api.dependencies import get_container, get_current_user
from app.core.container import RequestContainer
from app.domain.entities.user import UserEntity

router = APIRouter(prefix="/shares", tags=["shares"])

_PNG = b"\x89PNG\r\n\x1a\n"
_MAX_IMAGE_BYTES = 2_000_000


class ShareRequest(BaseModel):
    # A PNG in base64, drawn by the app itself.
    image: Annotated[str, StringConstraints(max_length=3_000_000)]


class ShareResponse(BaseModel):
    path: str  # of the public picture, to be joined with the address of the app


@router.post("", response_model=ShareResponse, status_code=status.HTTP_201_CREATED)
async def create_share(
    request: ShareRequest,
    _user: UserEntity = Depends(get_current_user),
    container: RequestContainer = Depends(get_container),
) -> ShareResponse:
    try:
        image = base64.b64decode(request.image, validate=True)
    except binascii.Error:
        image = b""
    if not image.startswith(_PNG) or len(image) > _MAX_IMAGE_BYTES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "not a png")
    token = container.share_store().save(image)
    return ShareResponse(path=f"/api/shares/{token}.png")


@router.get("/{token}.png", include_in_schema=False)
async def get_share(token: str, container: RequestContainer = Depends(get_container)) -> Response:
    """Open on purpose: Telegram fetches it. The token is the secret."""
    image = container.share_store().read(token)
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return Response(
        image, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"}
    )
