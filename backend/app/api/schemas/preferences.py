from datetime import date
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.domain.entities.exercise import Muscle, MuscleGroup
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

Rest = Annotated[int, Field(ge=0, le=900)] | None


class SettingsData(BaseModel):
    vibration: bool
    bot_messages: bool
    rest_compound_seconds: Rest  # null keeps the app default
    rest_isolation_seconds: Rest
    rest_warmup_seconds: Rest
    reserve: bool
    breaks: bool
    adjust: bool
    plateau: bool
    muscle_counter: bool
    muscle_targets: dict[Muscle, Annotated[int, Field(ge=1, le=60)]]


class SettingsResponse(SettingsData):
    default_rest_compound: int
    default_rest_isolation: int
    default_rest_warmup: int


class CoachSettingsData(BaseModel):
    cautions: Annotated[list[Area], Field(max_length=len(Area))]
    even_targets: bool = False  # read only here: PUT /admin/even-targets changes it
    excluded: Annotated[list[Area], Field(max_length=len(Area))] = []
    reserve_mode: ReserveMode
    keep_awake: bool
    first_weight_help: bool | None  # null decides by experience
    readiness: bool
    seen_whats_new: bool
    pair_rest_seconds: Annotated[int, Field(ge=30, le=900)] = 120
    bar_weight: Annotated[float, Field(ge=0, le=50)]
    smallest_plate: Annotated[float, Field(gt=0, le=25)]
    accent: Accent = Accent.BLUE
    blue_cups: bool = True
    secondary_muscles: bool = False
    reminder: bool = False
    reminder_hour: Annotated[int, Field(ge=0, le=23)] = 18
    timezone: Annotated[str, StringConstraints(max_length=64)] | None = None
    accents: Annotated[list[MuscleGroup], Field(max_length=2)] = []
    weekly_summary: bool = True
    progress_messages: bool = True
    summary_day: Annotated[int, Field(ge=1, le=7)] = 7
    summary_hour: Annotated[int, Field(ge=0, le=23)] = 19
    weigh_reminder: bool = True
    last_set_rest: bool = False
    last_set_rest_seconds: Annotated[int, Field(ge=15, le=600)] = 60
    last_set_rest_declined: bool = False
    terms_accepted_at: Annotated[str, StringConstraints(max_length=40)] | None = None
    lessons_read: Annotated[
        list[Annotated[str, StringConstraints(max_length=32)]], Field(max_length=60)
    ] = []

    @field_validator("timezone")
    @classmethod
    def _known_zone(cls, value: str | None) -> str | None:
        try:
            ZoneInfo(value or "UTC")
        except ZoneInfoNotFoundError, ValueError:
            return None
        return value


class ProfileData(BaseModel):
    experience: Experience | None = None
    goal: Goal | None = None
    days_per_week: Annotated[int, Field(ge=1, le=7)] | None = None
    minutes: Annotated[int, Field(ge=10, le=300)] | None = None
    sex: Sex | None = None
    birth_year: Annotated[int, Field(ge=1920, le=date.today().year)] | None = None
    height_cm: Annotated[int, Field(ge=100, le=250)] | None = None
    body_weight: Annotated[float, Field(ge=30, le=300)] | None = None
    onboarded: bool = False
    hints_seen: list[Annotated[str, StringConstraints(max_length=32)]] = Field(
        default_factory=list, max_length=50
    )


class ProfileResponse(ProfileData):
    exercises_with_history: int


def map_settings_to_response(
    settings: UserSettingsEntity, compound: int, isolation: int, warmup: int
) -> SettingsResponse:
    return SettingsResponse(
        vibration=settings.vibration,
        bot_messages=settings.bot_messages,
        rest_compound_seconds=settings.rest_compound_seconds,
        rest_isolation_seconds=settings.rest_isolation_seconds,
        rest_warmup_seconds=settings.rest_warmup_seconds,
        reserve=settings.reserve,
        breaks=settings.breaks,
        adjust=settings.adjust,
        plateau=settings.plateau,
        muscle_counter=settings.muscle_counter,
        muscle_targets=settings.muscle_targets,
        default_rest_compound=compound,
        default_rest_isolation=isolation,
        default_rest_warmup=warmup,
    )


def map_data_to_user_settings(data: SettingsData) -> UserSettingsEntity:
    return UserSettingsEntity(**data.model_dump())


def map_profile_to_response(profile: ProfileEntity, exercises: int) -> ProfileResponse:
    return ProfileResponse(
        experience=profile.experience,
        goal=profile.goal,
        days_per_week=profile.days_per_week,
        minutes=profile.minutes,
        sex=profile.sex,
        birth_year=profile.birth_year,
        height_cm=profile.height_cm,
        body_weight=None if profile.body_weight is None else float(profile.body_weight),
        onboarded=profile.onboarded,
        hints_seen=list(profile.hints_seen),
        exercises_with_history=exercises,
    )


def map_data_to_profile(data: ProfileData) -> ProfileEntity:
    values = data.model_dump()
    weight = values.pop("body_weight")
    return ProfileEntity(**values, body_weight=None if weight is None else Decimal(str(weight)))


def map_coach_to_response(coach: CoachSettingsEntity) -> CoachSettingsData:
    return CoachSettingsData(
        cautions=list(coach.cautions),
        excluded=list(coach.excluded),
        reserve_mode=coach.reserve_mode,
        keep_awake=coach.keep_awake,
        first_weight_help=coach.first_weight_help,
        readiness=coach.readiness,
        seen_whats_new=coach.seen_whats_new,
        pair_rest_seconds=coach.pair_rest_seconds,
        bar_weight=float(coach.bar_weight),
        smallest_plate=float(coach.smallest_plate),
        accent=coach.accent,
        blue_cups=coach.blue_cups,
        secondary_muscles=coach.secondary_muscles,
        reminder=coach.reminder,
        reminder_hour=coach.reminder_hour,
        timezone=coach.timezone,
        accents=list(coach.accents),
        weekly_summary=coach.weekly_summary,
        progress_messages=coach.progress_messages,
        summary_day=coach.summary_day,
        summary_hour=coach.summary_hour,
        weigh_reminder=coach.weigh_reminder,
        last_set_rest=coach.last_set_rest,
        last_set_rest_seconds=coach.last_set_rest_seconds,
        last_set_rest_declined=coach.last_set_rest_declined,
        terms_accepted_at=coach.terms_accepted_at,
        lessons_read=list(coach.lessons_read),
        even_targets=coach.even_targets,
    )


def map_data_to_coach(data: CoachSettingsData) -> CoachSettingsEntity:
    values = data.model_dump()
    return CoachSettingsEntity(
        cautions=tuple(dict.fromkeys(values.pop("cautions"))),
        excluded=tuple(a for a in dict.fromkeys(values.pop("excluded")) if a != Area.OTHER),
        accents=tuple(dict.fromkeys(values.pop("accents"))),
        lessons_read=tuple(dict.fromkeys(values.pop("lessons_read"))),
        bar_weight=Decimal(str(values.pop("bar_weight"))),
        smallest_plate=Decimal(str(values.pop("smallest_plate"))),
        **values,
    )
