from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum

from app.domain.entities.exercise import Muscle


@dataclass(frozen=True)
class UserSettingsEntity:
    """Timer, optional rules and targets; None in a rest means the app default."""

    vibration: bool = True
    bot_messages: bool = True
    rest_compound_seconds: int | None = None
    rest_isolation_seconds: int | None = None
    rest_warmup_seconds: int | None = None
    reserve: bool = True
    breaks: bool = True
    adjust: bool = True
    plateau: bool = True
    muscle_counter: bool = True
    muscle_targets: dict[Muscle, int] = field(default_factory=dict)  # sets a week


class Experience(StrEnum):
    BEGINNER = "beginner"
    UP_TO_YEAR = "up_to_year"
    ONE_TO_THREE = "one_to_three"
    OVER_THREE = "over_three"


class Goal(StrEnum):
    MUSCLE = "muscle"
    STRENGTH = "strength"
    FITNESS = "fitness"


class Sex(StrEnum):
    MALE = "male"
    FEMALE = "female"


@dataclass(frozen=True)
class ProfileEntity:
    """Answers of the questionnaire; every one of them can be skipped."""

    experience: Experience | None = None
    goal: Goal | None = None
    days_per_week: int | None = None
    minutes: int | None = None
    sex: Sex | None = None
    birth_year: int | None = None
    height_cm: int | None = None
    body_weight: Decimal | None = None
    onboarded: bool = False
    hints_seen: tuple[str, ...] = ()
