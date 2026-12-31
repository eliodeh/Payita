"""Transaction history queries (read-only)."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.transaction import Transaction


def list_transactions(db: Session, user_id: int, type_filter: str | None = None) -> list[Transaction]:
    stmt = select(Transaction).where(Transaction.user_id == user_id)
    if type_filter:
        stmt = stmt.where(Transaction.type == type_filter)
    stmt = stmt.order_by(Transaction.id.desc())
    return list(db.scalars(stmt))


def get_transaction(db: Session, user_id: int, transaction_id: int) -> Transaction | None:
    return db.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id,
        )
    )
