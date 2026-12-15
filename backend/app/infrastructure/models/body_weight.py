from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db import Base


class BodyWeightModel(Base):
    __tablename__ = "body_weights"
    __table_args__ = (UniqueConstraint("user_id", "weighed_on", name="uq_body_weights_user_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    weighed_on: Mapped[date] = mapped_column(Date)
    kg: Mapped[Decimal] = mapped_column(Numeric(5, 1))
