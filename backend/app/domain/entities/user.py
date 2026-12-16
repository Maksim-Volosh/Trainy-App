from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NewUserEntity:
    telegram_id: int
    first_name: str


@dataclass(frozen=True)
class InactiveUserEntity:
    user_id: int
    telegram_id: int
    language: str  # of the user's interface
    last_seen_at: datetime  # the last visit, or the registration for those who never came back
    warned_at: datetime | None  # None if not warned since that visit


@dataclass(frozen=True)
class UserEntity:
    id: int
    telegram_id: int
    first_name: str
    # The version of the documents the user agreed to; None if they have not yet.
    consent_version: str | None = None
    # "ru" or "en", as the app last told; None until it does.
    language: str | None = None
