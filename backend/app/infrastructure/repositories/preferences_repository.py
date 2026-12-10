from dataclasses import asdict
from decimal import Decimal
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import Muscle
from app.domain.entities.preferences import (
    Experience,
    Goal,
    ProfileEntity,
    Sex,
    UserSettingsEntity,
)
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.infrastructure.models import UserModel


def map_json_to_settings(data: dict[str, Any] | None) -> UserSettingsEntity:
    data = dict(data or {})
    targets = {Muscle(k): v for k, v in data.pop("muscle_targets", {}).items()}
    return UserSettingsEntity(**data, muscle_targets=targets)


def map_json_to_profile(data: dict[str, Any] | None) -> ProfileEntity:
    data = data or {}
    weight = data.get("body_weight")
    return ProfileEntity(
        experience=Experience(data["experience"]) if data.get("experience") else None,
        goal=Goal(data["goal"]) if data.get("goal") else None,
        days_per_week=data.get("days_per_week"),
        minutes=data.get("minutes"),
        sex=Sex(data["sex"]) if data.get("sex") else None,
        birth_year=data.get("birth_year"),
        height_cm=data.get("height_cm"),
        body_weight=None if weight is None else Decimal(weight),
        onboarded=data.get("onboarded", False),
        hints_seen=tuple(data.get("hints_seen", ())),
    )


class PreferencesRepository(IPreferencesRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_settings(self, user_id: int) -> UserSettingsEntity:
        statement = select(UserModel.settings).where(UserModel.id == user_id)
        return map_json_to_settings(await self._session.scalar(statement))

    async def save_settings(self, user_id: int, settings: UserSettingsEntity) -> None:
        await self._session.execute(
            update(UserModel).where(UserModel.id == user_id).values(settings=asdict(settings))
        )

    async def get_profile(self, user_id: int) -> ProfileEntity:
        statement = select(UserModel.profile).where(UserModel.id == user_id)
        return map_json_to_profile(await self._session.scalar(statement))

    async def save_profile(self, user_id: int, profile: ProfileEntity) -> None:
        data = asdict(profile)
        if profile.body_weight is not None:
            data["body_weight"] = str(profile.body_weight)
        await self._session.execute(
            update(UserModel).where(UserModel.id == user_id).values(profile=data)
        )
