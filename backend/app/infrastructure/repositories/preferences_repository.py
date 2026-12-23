from dataclasses import asdict
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import func, literal, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import Muscle, MuscleGroup
from app.domain.entities.preferences import (
    Accent,
    Area,
    CoachSettingsEntity,
    Experience,
    Goal,
    LightWeekState,
    ProfileEntity,
    ReminderState,
    ReminderTarget,
    ReserveMode,
    Sex,
    SummaryTarget,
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
    groups = {group.value for group in MuscleGroup}
    return CoachSettingsEntity(
        cautions=tuple(areas[a] for a in data.get("cautions", ()) if a in areas),
        excluded=tuple(
            areas[a] for a in data.get("excluded", ()) if a in areas and a != Area.OTHER
        ),
        reserve_mode=modes.get(data.get("reserve_mode", ""), default.reserve_mode),
        keep_awake=data.get("keep_awake", default.keep_awake),
        first_weight_help=data.get("first_weight_help"),
        readiness=data.get("readiness", default.readiness),
        blue_cups=data.get("blue_cups", default.blue_cups),
        secondary_muscles=bool(data.get("secondary_muscles", default.secondary_muscles)),
        seen_whats_new=data.get("seen_whats_new", default.seen_whats_new),
        pair_rest_seconds=data.get("pair_rest_seconds", default.pair_rest_seconds),
        bar_weight=Decimal(data.get("bar_weight", default.bar_weight)),
        smallest_plate=Decimal(data.get("smallest_plate", default.smallest_plate)),
        accent=accents.get(data.get("accent", ""), default.accent),
        reminder=bool(data.get("reminder", default.reminder)),
        reminder_hour=min(23, max(0, int(data.get("reminder_hour", default.reminder_hour)))),
        timezone=data.get("timezone"),
        accents=tuple(
            dict.fromkeys(MuscleGroup(g) for g in data.get("accents", ()) if g in groups)
        )[:2],
        weekly_summary=bool(data.get("weekly_summary", default.weekly_summary)),
        progress_messages=bool(data.get("progress_messages", default.progress_messages)),
        summary_day=min(7, max(1, int(data.get("summary_day", default.summary_day)))),
        summary_hour=min(23, max(0, int(data.get("summary_hour", default.summary_hour)))),
        weigh_reminder=bool(data.get("weigh_reminder", default.weigh_reminder)),
        last_set_rest=bool(data.get("last_set_rest", default.last_set_rest)),
        last_set_rest_seconds=min(
            600, max(15, int(data.get("last_set_rest_seconds", default.last_set_rest_seconds)))
        ),
        last_set_rest_declined=bool(
            data.get("last_set_rest_declined", default.last_set_rest_declined)
        ),
        terms_accepted_at=data.get("terms_accepted_at"),
        lessons_read=tuple(dict.fromkeys(str(i)[:32] for i in data.get("lessons_read", ())))[:60],
        even_targets=bool(data.get("even_targets", False)),
    )


def map_json_to_reminder_state(data: dict[str, Any] | None) -> ReminderState:
    data = data or {}
    sent = data.get("reminder_sent_on")
    return ReminderState(
        sent_on=None if sent is None else date.fromisoformat(sent),
        streak=int(data.get("reminder_streak", 0)),
    )


def _sent_week(data: dict[str, Any] | None) -> date | None:
    sent = (data or {}).get("summary_sent_week")
    return None if sent is None else date.fromisoformat(sent)


_STATE = {
    "reminder_sent_on",
    "reminder_streak",
    "summary_sent_week",
    "survey_sent",
    "survey_off",
    "survey_wait",
    "path_first_seen_on",
    "path_finished_on",
    "path_hidden",
    "path_skipped",
    "path_seen",
    "path_celebrated",
    "path_history_none",
    "path_icon",
    "light_week",
    "light_week_declined_on",
}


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
        # What the bot remembers about its reminders is kept.
        old = await self._session.scalar(select(UserModel.coach).where(UserModel.id == user_id))
        kept = {k: v for k, v in (old or {}).items() if k in _STATE}
        await self._session.execute(
            update(UserModel).where(UserModel.id == user_id).values(coach=kept | data)
        )

    async def list_reminder_targets(self) -> list[ReminderTarget]:
        rows = await self._session.execute(
            select(UserModel.id, UserModel.telegram_id, UserModel.coach, UserModel.language).where(
                UserModel.coach["reminder"].as_boolean().is_(True)
            )
        )
        return [
            ReminderTarget(
                user_id,
                telegram_id,
                map_json_to_coach(coach),
                map_json_to_reminder_state(coach),
                language or "ru",
            )
            for user_id, telegram_id, coach, language in rows
        ]

    async def save_reminder_state(self, user_id: int, state: ReminderState) -> None:
        old = await self._session.scalar(select(UserModel.coach).where(UserModel.id == user_id))
        data = dict(old or {})
        data["reminder_sent_on"] = None if state.sent_on is None else state.sent_on.isoformat()
        data["reminder_streak"] = state.streak
        await self._session.execute(
            update(UserModel).where(UserModel.id == user_id).values(coach=data)
        )

    async def get_light_week(self, user_id: int) -> LightWeekState:
        data = await self._session.scalar(select(UserModel.coach).where(UserModel.id == user_id))
        data = data or {}

        def day(key: str) -> date | None:
            return None if data.get(key) is None else date.fromisoformat(data[key])

        return LightWeekState(day("light_week"), day("light_week_declined_on"))

    async def save_light_week(self, user_id: int, state: LightWeekState) -> None:
        values = {
            "light_week": None if state.week is None else state.week.isoformat(),
            "light_week_declined_on": (
                None if state.declined_on is None else state.declined_on.isoformat()
            ),
        }
        # In one statement, so that a setting saved at the same time is not lost.
        await self._session.execute(
            update(UserModel)
            .where(UserModel.id == user_id)
            .values(coach=func.coalesce(UserModel.coach, literal({}, JSONB)).concat(values))
        )

    async def list_summary_targets(self) -> list[SummaryTarget]:
        rows = await self._session.execute(
            select(UserModel.id, UserModel.telegram_id, UserModel.coach, UserModel.language).where(
                UserModel.coach["weekly_summary"].astext.is_distinct_from("false")
            )
        )
        return [
            SummaryTarget(
                user_id, telegram_id, map_json_to_coach(coach), _sent_week(coach), language or "ru"
            )
            for user_id, telegram_id, coach, language in rows
        ]

    async def claim_summary(self, user_id: int, week: date) -> bool:
        """Remember the week as sent; only one caller gets True for a week."""
        statement = (
            update(UserModel)
            .where(
                UserModel.id == user_id,
                UserModel.coach["summary_sent_week"].astext.is_distinct_from(week.isoformat()),
            )
            .values(
                coach=func.coalesce(UserModel.coach, literal({}, JSONB)).concat(
                    {"summary_sent_week": week.isoformat()}
                )
            )
            .returning(UserModel.id)
        )
        return await self._session.scalar(statement) is not None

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
