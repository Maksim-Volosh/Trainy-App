from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class WorkoutModel(Base):
    __tablename__ = "workouts"
    __table_args__ = (
        # One workout per day of an imported history.
        Index(
            "uq_workouts_imported_day",
            "user_id",
            "performed_on",
            unique=True,
            postgresql_where=text("source = 'import'"),
        ),
        Index("ix_workouts_user_day", "user_id", "performed_on"),
        # At most one workout in progress.
        Index(
            "uq_workouts_active",
            "user_id",
            unique=True,
            postgresql_where=text("finished_at IS NULL AND source <> 'import'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    performed_on: Mapped[date] = mapped_column(Date)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    program_day_id: Mapped[int | None] = mapped_column(
        ForeignKey("program_days.id", ondelete="SET NULL")
    )
    day_name: Mapped[str | None] = mapped_column(String(80))
    feeling: Mapped[int | None] = mapped_column(SmallInteger)
    felt_easier: Mapped[str | None] = mapped_column(String(16))
    note: Mapped[str | None] = mapped_column(Text)
    break_reason: Mapped[str | None] = mapped_column(String(16))
    rest_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rest_seconds: Mapped[int | None]
    rest_workout_exercise_id: Mapped[int | None]
    time_budget: Mapped[int | None] = mapped_column(SmallInteger)
    # What was cut to fit the budget; SQL NULL when nothing was.
    trimmed: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    light_week: Mapped[bool] = mapped_column(server_default=false(), default=False)


class WorkoutExerciseModel(Base):
    __tablename__ = "workout_exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_id: Mapped[int] = mapped_column(
        ForeignKey("workouts.id", ondelete="CASCADE"), index=True
    )
    # No cascade: an exercise with history must not disappear. The check is deferred so
    # that deleting a user can remove their history and own exercises in one go.
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", deferrable=True, initially="DEFERRED"), index=True
    )
    position: Mapped[int]
    scheme: Mapped[str | None] = mapped_column(String(16))
    sets: Mapped[int | None]
    reps_low: Mapped[int | None]
    reps_high: Mapped[int | None]
    progression: Mapped[str | None] = mapped_column(String(16))  # None: by repetitions
    rest_seconds: Mapped[int | None]
    replaced_exercise_id: Mapped[int | None] = mapped_column(
        ForeignKey("exercises.id", deferrable=True, initially="DEFERRED")
    )
    replace_reason: Mapped[str | None] = mapped_column(String(16))
    pain_area: Mapped[str | None] = mapped_column(String(16))
    superset_group: Mapped[int | None] = mapped_column(SmallInteger)
    hardship: Mapped[str | None] = mapped_column(String(16))
    warmup: Mapped[str | None] = mapped_column(String(8))


class SetModel(Base):
    __tablename__ = "sets"
    __table_args__ = (UniqueConstraint("workout_exercise_id", "client_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_exercise_id: Mapped[int] = mapped_column(
        ForeignKey("workout_exercises.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]
    type: Mapped[str] = mapped_column(String(16))
    weight: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    reps: Mapped[int]
    reps_in_reserve: Mapped[int | None]
    note: Mapped[str | None] = mapped_column(Text)
    distance_km: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    timed: Mapped[bool] = mapped_column(server_default="false")
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    import_key: Mapped[str | None] = mapped_column(Text, unique=True)
    # Chosen by the app, so a repeated request does not add the set twice.
    client_key: Mapped[str | None] = mapped_column(String(40))


class RestMessageModel(Base):
    """A "rest is over" message of the bot: waiting to be sent or to be deleted."""

    __tablename__ = "rest_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    exercise_name: Mapped[str] = mapped_column(String(120))
    set_number: Mapped[int]
    fire_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    message_id: Mapped[int | None] = mapped_column(BigInteger)
    delete_requested: Mapped[bool]
