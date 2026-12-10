from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class PlanChangeModel(Base):
    __tablename__ = "plan_changes"
    __table_args__ = (UniqueConstraint("user_id", "day_id", "original_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day_id: Mapped[int] = mapped_column(
        ForeignKey("program_days.id", ondelete="CASCADE"), index=True
    )
    original_date: Mapped[date]
    moved_to: Mapped[date | None]
    reason: Mapped[str | None] = mapped_column(String(16))
