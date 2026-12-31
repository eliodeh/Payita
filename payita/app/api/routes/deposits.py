"""Deposit routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionRead
from app.services.deposit_service import InvalidAmountError, create_deposit

router = APIRouter(prefix="/deposits", tags=["deposits"])


class DepositCreate(BaseModel):
    amount_minor_units: int = Field(..., gt=0)
    reference: str | None = None


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_deposit_route(
    body: DepositCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Transaction:
    try:
        return create_deposit(db, current_user.id, body.amount_minor_units, body.reference)
    except InvalidAmountError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
