from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class SurveyAnswerModel(Base):
    __tablename__ = "survey_answers"
    __table_args__ = (
        UniqueConstraint("user_id", "touch", "question", name="uq_survey_answers_question"),
        Index("ix_survey_answers_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    touch: Mapped[str] = mapped_column(String(8))
    question: Mapped[str] = mapped_column(String(8))
    # The key of the button; None when only words were given.
    choice: Mapped[str | None] = mapped_column(String(24))
    text: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # None until the bot has told the owner the words.
    sent_to_owner_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
