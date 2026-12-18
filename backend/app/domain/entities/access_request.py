from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class AccessStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


@dataclass(frozen=True)
class NewAccessRequestEntity:
    telegram_id: int
    first_name: str
    username: str | None
    language: str | None


@dataclass(frozen=True)
class AccessRequestEntity:
    id: int
    telegram_id: int
    first_name: str
    username: str | None
    language: str | None
    status: AccessStatus
    created_at: datetime
    decided_at: datetime | None
