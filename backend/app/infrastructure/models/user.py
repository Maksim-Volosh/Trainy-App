from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    first_name: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # None until the user changes something; missing keys mean the defaults.
    settings: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    profile: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # Added by alembic_exp: whatever the first version of the app does not know.
    coach: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # "ru" or "en": the language of the interface, as the app last told it; None before that.
    language: Mapped[str | None] = mapped_column(String(5))
    # When the bot warned that an account nobody opens will be deleted.
    inactivity_warned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # What the user agreed to: {"version", "accepted_at", "items", "history": [...]}.
    consent: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
