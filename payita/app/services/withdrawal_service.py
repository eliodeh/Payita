"""Withdrawal business logic with balance protection."""
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from app.services.wallet_service import get_or_create_wallet


class InvalidAmountError(Exception):
    pass


class InsufficientFundsError(Exception):
    pass


def _reference() -> str:
    return f"wd_{uuid.uuid4().hex}"


def request_withdrawal(db: Session, user_id: int, amount_minor_units: int,
                       reference: str | None = None) -> Transaction:
    if amount_minor_units is None or amount_minor_units <= 0:
        raise InvalidAmountError("amount_minor_units must be a positive integer")

    if reference:
        existing = db.scalar(select(Transaction).where(Transaction.reference == reference))
        if existing is not None:
            return existing  # idempotent replay, no second debit

    wallet = get_or_create_wallet(db, user_id)
    if wallet.balance_minor_units < amount_minor_units:
        raise InsufficientFundsError(
            f"insufficient funds: balance {wallet.balance_minor_units}, requested {amount_minor_units}"
        )

    ref = reference or _reference()
    wallet.balance_minor_units -= amount_minor_units
    tx = Transaction(
        wallet_id=wallet.id,
        user_id=user_id,
        amount_minor_units=amount_minor_units,
        type="withdrawal",
        status="completed",
        reference=ref,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx
