from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.domain.entities.exercise import Muscle, MuscleGroup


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


class Area(StrEnum):
    """A part of the body the user wants to take care of."""

    SHOULDER = "shoulder"
    ELBOW = "elbow"
    WRIST = "wrist"
    KNEE = "knee"
    BACK = "back"
    OTHER = "other"


class ReserveMode(StrEnum):
    """When a set asks how many more reps were left."""

    AUTO = "auto"
    ALWAYS = "always"
    NEVER = "never"


class Accent(StrEnum):
    """The colour of the main actions; the app draws each one itself."""

    ORANGE = "orange"
    BLUE = "blue"
    VIOLET = "violet"
    PINK = "pink"


@dataclass(frozen=True)
class CoachSettingsEntity:
    """Settings the first version of the app does not know, stored apart from its own.

    Every field has a default: a user who has saved nothing yet gets them.
    """

    cautions: tuple[Area, ...] = ()
    excluded: tuple[Area, ...] = ()  # no exercise of these areas in made programs or replacements
    reserve_mode: ReserveMode = ReserveMode.AUTO
    keep_awake: bool = True
    first_weight_help: bool | None = None  # None decides by experience
    readiness: bool = True
    blue_cups: bool = True  # show the cups for the best since a break
    secondary_muscles: bool = False  # the muscle counter takes a helping muscle as half a set
    seen_whats_new: bool = False
    pair_rest_seconds: int = 120  # after both exercises of a superset
    bar_weight: Decimal = Decimal("20")
    smallest_plate: Decimal = Decimal("1.25")
    accent: Accent = Accent.BLUE
    reminder: bool = False  # the bot reminds about a workout
    reminder_hour: int = 18  # local hour of the day
    timezone: str | None = None  # IANA name; the reminder hour is read in it
    accents: tuple[MuscleGroup, ...] = ()  # groups to improve first, at most two
    weekly_summary: bool = True  # the bot sends the week's summary
    progress_messages: bool = True  # the bot tells when the progress of an exercise changed
    summary_day: int = 7  # ISO weekday, 7 is Sunday; read in the user's time zone
    summary_hour: int = 19
    weigh_reminder: bool = True  # the home screen suggests a weighing once a week
    last_set_rest: bool = False  # more rest before the last set of an exercise
    last_set_rest_seconds: int = 60  # how much more
    last_set_rest_declined: bool = False  # the user said no to the suggestion to turn it on
    terms_accepted_at: str | None = None  # when the user accepted the terms (ISO time)
    # Ids of the knowledge base lessons read, and "card" once the Today card is closed.
    lessons_read: tuple[str, ...] = ()
    # Even targets and all that goes with them, still on trial: only an admin changes it.
    even_targets: bool = False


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


@dataclass(frozen=True)
class ReminderState:
    """What the bot remembers about its reminders, apart from the settings."""

    sent_on: date | None = None  # the local day of the last reminder
    streak: int = 0  # reminders in a row that no workout followed


@dataclass(frozen=True)
class LightWeekState:
    """The light week chosen by the user, apart from the settings."""

    week: date | None = None  # its Monday
    declined_on: date | None = None  # the last "not now" to the offer


@dataclass(frozen=True)
class ReminderTarget:
    user_id: int
    telegram_id: int
    coach: CoachSettingsEntity
    state: ReminderState
    language: str  # of the user's interface


@dataclass(frozen=True)
class SummaryTarget:
    user_id: int
    telegram_id: int
    coach: CoachSettingsEntity
    sent_week: date | None  # the Monday of the last week reported on
    language: str  # of the user's interface
