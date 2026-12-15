from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class FeedbackKind(StrEnum):
    BUG = "bug"
    IDEA = "idea"
    QUESTION = "question"


@dataclass(frozen=True)
class NewFeedbackEntity:
    user_id: int
    kind: FeedbackKind
    text: str
    app_version: str


@dataclass(frozen=True)
class FeedbackEntity:
    id: int
    user_id: int
    user_name: str
    kind: FeedbackKind
    text: str
    app_version: str
    created_at: datetime


@dataclass(frozen=True)
class AdminUserEntity:
    first_name: str
    telegram_id: int
    workouts: int
    joined_at: datetime
    last_seen_at: datetime | None


@dataclass(frozen=True)
class AdminOverview:
    users_total: int
    users_week: int
    workouts_total: int
    workouts_week: int
    users: tuple[AdminUserEntity, ...]
    feedback: tuple[FeedbackEntity, ...]
