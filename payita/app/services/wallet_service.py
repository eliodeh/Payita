"""Wallet business logic."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.wallet import Wallet

DEFAULT_CURRENCY = "NGN"


def get_wallet(db: Session, user_id: int) -> Wallet | None:
    return db.scalar(select(Wallet).where(Wallet.user_id == user_id))


def get_or_create_wallet(db: Session, user_id: int) -> Wallet:
    """Return the user's wallet, creating a zero-balance one if absent."""
    wallet = get_wallet(db, user_id)
    if wallet is not None:
        return wallet
    wallet = Wallet(
        user_id=user_id,
        balance_minor_units=0,
        currency=DEFAULT_CURRENCY,
    )
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    return wallet
