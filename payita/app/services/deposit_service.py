"""Deposit business logic.

The payment-provider call is an explicit sandbox/mock boundary: replace
`_sandbox_charge` with a real provider (e.g. Paystack/Flutterwave) charge and
verified webhook before crediting in production.
"""
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from app.services.wallet_service import get_or_create_wallet


class InvalidAmountError(Exception):
    pass


def _reference() -> str:
    return f"dep_{uuid.uuid4().hex}"


def _sandbox_charge(amount_minor_units: int, reference: str) -> dict:
    # Simulated successful provider charge (no real money movement).
    return {"provider": "sandbox", "status": "success", "provider_ref": reference}


def create_deposit(db: Session, user_id: int, amount_minor_units: int,
                   reference: str | None = None) -> Transaction:
    if amount_minor_units is None or amount_minor_units <= 0:
        raise InvalidAmountError("amount_minor_units must be a positive integer")

    # Idempotency: a replayed reference returns the original transaction and
    # must NOT credit the wallet twice.
    if reference:
        existing = db.scalar(select(Transaction).where(Transaction.reference == reference))
        if existing is not None:
            return existing

    ref = reference or _reference()
    charge = _sandbox_charge(amount_minor_units, ref)
    wallet = get_or_create_wallet(db, user_id)
    wallet.balance_minor_units += amount_minor_units
    tx = Transaction(
        wallet_id=wallet.id,
        user_id=user_id,
        amount_minor_units=amount_minor_units,
        type="deposit",
        status="completed" if charge.get("status") == "success" else "pending",
        reference=ref,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx
