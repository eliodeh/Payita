"""Base model with common fields for all Payita models."""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

# All Payita models share the declarative Base defined in app.database.session
# so that Alembic (target_metadata = Base.metadata) and the test suite see a
# single, consistent table registry.
from app.database.session import Base  # noqa: F401  (re-exported for models)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
