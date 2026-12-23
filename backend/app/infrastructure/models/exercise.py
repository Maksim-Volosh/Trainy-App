from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text, UniqueConstraint, false
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class ExerciseModel(Base):
    __tablename__ = "exercises"
    # NULL owners are distinct, so this only limits the names of one user.
    __table_args__ = (UniqueConstraint("owner_id", "name_key", name="uq_exercises_owner_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    slug: Mapped[str | None] = mapped_column(String(64), unique=True)
    name_ru: Mapped[str] = mapped_column(String(120))
    name_en: Mapped[str | None] = mapped_column(String(120))
    synonyms: Mapped[list[str]] = mapped_column(ARRAY(Text))
    name_key: Mapped[str] = mapped_column(Text)
    search_text: Mapped[str] = mapped_column(Text)
    primary_muscles: Mapped[list[str]] = mapped_column(ARRAY(String(16)))
    secondary_muscles: Mapped[list[str]] = mapped_column(ARRAY(String(16)))
    equipment: Mapped[str] = mapped_column(String(16))
    movement_type: Mapped[str] = mapped_column(String(24))
    is_compound: Mapped[bool]
    weight_type: Mapped[str] = mapped_column(String(16))
    step: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    images: Mapped[list[str]] = mapped_column(ARRAY(Text))
    technique: Mapped[list[str]] = mapped_column(ARRAY(Text))
    technique_mistakes: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    technique_tips: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    # English technique; empty until translated, then the Russian one is shown.
    technique_en: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    technique_mistakes_en: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    technique_tips_en: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    hidden: Mapped[bool] = mapped_column(server_default="false")
    record_type: Mapped[str] = mapped_column(String(16), server_default="weighted")
    has_distance: Mapped[bool] = mapped_column(server_default="false")


class ExerciseSettingsModel(Base):
    __tablename__ = "exercise_settings"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True
    )
    step: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    rest_seconds: Mapped[int | None]
    weight_type: Mapped[str | None] = mapped_column(String(16))
    note: Mapped[str | None] = mapped_column(Text)
    last_set_rest: Mapped[bool | None]
    range_kept: Mapped[bool] = mapped_column(server_default=false())
    even_targets: Mapped[bool | None]
