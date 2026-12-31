"""Wallet routes: view the authenticated user's wallet."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.wallet import WalletRead
from app.services.wallet_service import get_or_create_wallet

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("", response_model=WalletRead)
def read_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletRead:
    """Return the current user's wallet (auto-created with zero balance)."""
    wallet = get_or_create_wallet(db, current_user.id)
    return WalletRead.model_validate(wallet)
