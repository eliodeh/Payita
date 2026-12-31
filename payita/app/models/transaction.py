"""Transaction model - auditable financial activity record."""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Transaction(Base, TimestampMixin):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    amount_minor_units: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # deposit, withdrawal, transfer
    status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)  # pending, completed, failed
    reference: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    wallet: Mapped["Wallet"] = relationship(back_populates="transactions")
    user: Mapped["User"] = relationship(back_populates="transactions")
