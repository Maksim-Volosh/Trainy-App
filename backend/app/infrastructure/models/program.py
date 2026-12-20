from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, SmallInteger, String, false, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class ProgramModel(Base):
    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    schedule: Mapped[str] = mapped_column(String(16))
    is_active: Mapped[bool]
    scheme: Mapped[str] = mapped_column(String(16), server_default="straight")
    sets: Mapped[int] = mapped_column(server_default="3")
    reps_low: Mapped[int] = mapped_column(server_default="8")
    reps_high: Mapped[int] = mapped_column(server_default="12")
    progression: Mapped[str] = mapped_column(String(16), server_default="reps")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # What was left out of a program made for the user, and why: a list of objects.
    adjustments: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)


class ProgramDayModel(Base):
    __tablename__ = "program_days"

    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]
    name: Mapped[str] = mapped_column(String(80))
    weekdays: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))


class ProgramExerciseModel(Base):
    __tablename__ = "program_exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    day_id: Mapped[int] = mapped_column(
        ForeignKey("program_days.id", ondelete="CASCADE"), index=True
    )
    # Deferred for the same reason as in workouts: deleting a user removes both sides.
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", deferrable=True, initially="DEFERRED"), index=True
    )
    position: Mapped[int]
    scheme: Mapped[str] = mapped_column(String(16))
    sets: Mapped[int]
    reps_low: Mapped[int]
    reps_high: Mapped[int]
    rest_seconds: Mapped[int | None]
    progression: Mapped[str] = mapped_column(String(16), server_default="reps")
    custom: Mapped[bool] = mapped_column(server_default=false())
    priority: Mapped[bool | None]  # the main one, kept when time is short; None: auto
    superset_group: Mapped[int | None] = mapped_column(SmallInteger)
    warmup: Mapped[str | None] = mapped_column(String(8))
