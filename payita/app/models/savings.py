"""Savings model - savings accounts or goals."""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Savings(Base, TimestampMixin):
    __tablename__ = "savings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    goal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    target_amount_minor_units: Mapped[int] = mapped_column(Integer, nullable=False)
    current_amount_minor_units: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="NGN", nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="savings")
