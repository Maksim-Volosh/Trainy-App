from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.application.services.init_data import InitDataVerifier
from app.application.use_cases.authenticate_user import AuthenticateUser
from app.core.config import Settings
from app.infrastructure.db import UnitOfWork
from app.infrastructure.repositories.user_repository import UserRepository


class RequestContainer:
    """Builds the objects of one request on top of its database session."""

    def __init__(self, settings: Settings, session: AsyncSession) -> None:
        self._settings = settings
        self._session = session

    def authenticate_user(self) -> AuthenticateUser:
        return AuthenticateUser(
            verifier=InitDataVerifier(
                bot_token=self._settings.bot_token.get_secret_value(),
                ttl_seconds=self._settings.init_data_ttl_seconds,
            ),
            users=UserRepository(self._session),
            uow=UnitOfWork(self._session),
            allowed_telegram_ids=self._settings.allowed_telegram_ids,
        )


class Container:
    def __init__(self, settings: Settings) -> None:
        self._engine = create_async_engine(settings.database_url, pool_pre_ping=True)
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)
        self._settings = settings

    @asynccontextmanager
    async def request_scope(self) -> AsyncIterator[RequestContainer]:
        async with self._sessions() as session:
            yield RequestContainer(self._settings, session)

    async def close(self) -> None:
        await self._engine.dispose()
