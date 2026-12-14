from dataclasses import asdict
from decimal import Decimal
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import Muscle
from app.domain.entities.preferences import (
    Accent,
    Area,
    CoachSettingsEntity,
    Experience,
    Goal,
    ProfileEntity,
    ReserveMode,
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


def map_json_to_coach(data: dict[str, Any] | None) -> CoachSettingsEntity:
    # Tolerant on purpose: a missing or unknown key or value means the default.
    data = data or {}
    default = CoachSettingsEntity()
    areas = {area.value: area for area in Area}
    modes = {mode.value: mode for mode in ReserveMode}
    accents = {accent.value: accent for accent in Accent}
    return CoachSettingsEntity(
        cautions=tuple(areas[a] for a in data.get("cautions", ()) if a in areas),
        reserve_mode=modes.get(data.get("reserve_mode", ""), default.reserve_mode),
        keep_awake=data.get("keep_awake", default.keep_awake),
        first_weight_help=data.get("first_weight_help"),
        readiness=data.get("readiness", default.readiness),
        blue_cups=data.get("blue_cups", default.blue_cups),
        seen_whats_new=data.get("seen_whats_new", default.seen_whats_new),
        pair_rest_seconds=data.get("pair_rest_seconds", default.pair_rest_seconds),
        bar_weight=Decimal(data.get("bar_weight", default.bar_weight)),
        smallest_plate=Decimal(data.get("smallest_plate", default.smallest_plate)),
        accent=accents.get(data.get("accent", ""), default.accent),
    )


class PreferencesRepository(IPreferencesRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_coach(self, user_id: int) -> CoachSettingsEntity:
        statement = select(UserModel.coach).where(UserModel.id == user_id)
        return map_json_to_coach(await self._session.scalar(statement))

    async def save_coach(self, user_id: int, coach: CoachSettingsEntity) -> None:
        data = asdict(coach)
        data["bar_weight"] = str(coach.bar_weight)
        data["smallest_plate"] = str(coach.smallest_plate)
        await self._session.execute(
            update(UserModel).where(UserModel.id == user_id).values(coach=data)
        )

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
