from collections.abc import AsyncIterator

from fastapi import Depends, Header, Request

from app.core.container import Container, RequestContainer
from app.domain.entities.user import UserEntity


async def get_container(request: Request) -> AsyncIterator[RequestContainer]:
    container: Container = request.app.state.container
    async with container.request_scope() as scope:
        yield scope


async def get_current_user(
    x_init_data: str = Header(default=""),
    container: RequestContainer = Depends(get_container),
) -> UserEntity:
    return await container.authenticate_user().execute(x_init_data)
