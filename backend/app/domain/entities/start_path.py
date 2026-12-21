from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from app.domain.entities.preferences import Experience


class StepId(StrEnum):
    HELLO = "hello"
    PROFILE = "profile"
    PROGRAM = "program"
    HISTORY = "history"
    ICON = "icon"
    FIRST_WORKOUT = "first_workout"
    ARTICLE = "article"
    SECOND_WORKOUT = "second_workout"
    REMINDER = "reminder"
    REVIEW = "review"


class StepState(StrEnum):
    DONE = "done"
    NEXT = "next"
    AHEAD = "ahead"
    SKIPPED = "skipped"


class Milestone(StrEnum):
    BASE = "base"
    TRAINING = "training"
    REVIEW = "review"


class IconState(StrEnum):
    """What the app told about putting itself on the home screen of the phone."""

    ADDED = "added"
    CAN = "can"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class PathFacts:
    """What is true about the user now; the steps are worked out from it."""

    onboarded: bool
    experience: Experience | None
    has_body_weight: bool
    has_program: bool
    imported_workouts: int
    own_workouts: int  # done in the app, with sets
    lessons_read: int
    reminder_on: bool
    best_exercise_workouts: int  # the most workouts of any one exercise, imported ones included
    review_ready: bool  # some exercise has a status, not "little data"


@dataclass(frozen=True)
class PathState:
    """What the app remembers about the path of one user."""

    first_seen_on: date | None = None  # None: the card was never shown
    finished_on: date | None = None
    hidden: bool = False
    skipped: tuple[str, ...] = ()
    seen: tuple[str, ...] = ()  # steps the user was told about as done
    celebrated: tuple[str, ...] = ()  # milestones that had their small celebration
    history_none: bool = False  # "I start from zero"
    icon: IconState | None = None


@dataclass(frozen=True)
class PathStep:
    id: StepId
    milestone: Milestone
    state: StepState


@dataclass(frozen=True)
class StartPath:
    steps: tuple[PathStep, ...]
    done: int
    total: int
    next_id: StepId | None  # None: no action is left, only the wait for the review
    milestones_done: tuple[Milestone, ...]
    news: tuple[StepId, ...] = field(default=())  # done since the user was last told
    celebrate: Milestone | None = None
    intro: bool = False  # the first time the card is shown
    finished: bool = False
    own_workouts: int = 0
    workouts_to_review: int = 0
