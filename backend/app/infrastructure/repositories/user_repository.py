from datetime import date, datetime, timedelta

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import InactiveUserEntity, NewUserEntity, UserEntity
from app.domain.interfaces.user_repository import IUserRepository
from app.infrastructure.models import UserModel


def map_model_to_entity(model: UserModel) -> UserEntity:
    version = (model.consent or {}).get("version")
    return UserEntity(
        id=model.id,
        telegram_id=model.telegram_id,
        first_name=model.first_name,
        consent_version=version if isinstance(version, str) else None,
        language=model.language,
    )


class UserRepository(IUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_telegram_id(self, telegram_id: int) -> UserEntity | None:
        query = select(UserModel).where(UserModel.telegram_id == telegram_id)
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def registered_on(self, user_id: int) -> date | None:
        created = await self._session.scalar(
            select(UserModel.created_at).where(UserModel.id == user_id)
        )
        return None if created is None else created.date()

    async def create_if_absent(self, user: NewUserEntity) -> UserEntity | None:
        query = (
            insert(UserModel)
            .values(telegram_id=user.telegram_id, first_name=user.first_name)
            .on_conflict_do_nothing(index_elements=[UserModel.telegram_id])
            .returning(UserModel)
        )
        model = await self._session.scalar(query)
        return None if model is None else map_model_to_entity(model)

    async def update_first_name(self, user_id: int, first_name: str) -> None:
        query = update(UserModel).where(UserModel.id == user_id).values(first_name=first_name)
        await self._session.execute(query)

    async def set_language(self, user_id: int, language: str) -> bool:
        query = (
            update(UserModel)
            .where(UserModel.id == user_id, UserModel.language.is_distinct_from(language))
            .values(language=language)
            .returning(UserModel.id)
        )
        return await self._session.scalar(query) is not None

    async def touch_last_seen(self, user_id: int, now: datetime, interval: timedelta) -> bool:
        query = (
            update(UserModel)
            .where(
                UserModel.id == user_id,
                or_(UserModel.last_seen_at.is_(None), UserModel.last_seen_at < now - interval),
            )
            .values(last_seen_at=now)
            .returning(UserModel.id)
        )
        return await self._session.scalar(query) is not None

    async def save_consent(
        self, user_id: int, version: str, accepted_at: datetime, items: list[str]
    ) -> None:
        model = await self._session.get(UserModel, user_id)
        if model is None:
            return
        old = model.consent or {}
        history = list(old.get("history", []))
        if old.get("version"):
            history.append({"version": old["version"], "accepted_at": old.get("accepted_at")})
        model.consent = {
            "version": version,
            "accepted_at": accepted_at.isoformat(),
            "items": items,
            "history": history,
        }

    async def list_inactive(self, seen_before: datetime) -> list[InactiveUserEntity]:
        seen = func.coalesce(UserModel.last_seen_at, UserModel.created_at)
        rows = await self._session.execute(
            select(
                UserModel.id,
                UserModel.telegram_id,
                UserModel.language,
                seen,
                UserModel.inactivity_warned_at,
            )
            .where(seen < seen_before)
            .order_by(UserModel.id)
        )
        return [
            InactiveUserEntity(user_id, telegram_id, language or "ru", last_seen, warned_at)
            for user_id, telegram_id, language, last_seen, warned_at in rows
        ]

    async def mark_warned(self, user_id: int, at: datetime) -> None:
        query = update(UserModel).where(UserModel.id == user_id).values(inactivity_warned_at=at)
        await self._session.execute(query)

    async def delete(self, user_id: int) -> None:
        await self._session.execute(delete(UserModel).where(UserModel.id == user_id))
