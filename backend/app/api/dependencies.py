from collections.abc import AsyncIterator

from fastapi import Depends, Header, Request

from app.core.container import Container, RequestContainer
from app.domain.entities.user import UserEntity


async def get_container(
    request: Request, x_language: str = Header(default="ru")
) -> AsyncIterator[RequestContainer]:
    container: Container = request.app.state.container
    # The language of the interface: the names and the technique of the library follow it.
    async with container.request_scope("en" if x_language == "en" else "ru") as scope:
        yield scope


async def get_current_user(
    x_init_data: str = Header(default=""),
    x_language: str | None = Header(default=None),
    container: RequestContainer = Depends(get_container),
) -> UserEntity:
    return await container.authenticate_user().execute(x_init_data, x_language)
