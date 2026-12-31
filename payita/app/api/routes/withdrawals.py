"""Withdrawal routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.transaction import TransactionRead
from app.services.withdrawal_service import (
    InsufficientFundsError, InvalidAmountError, request_withdrawal,
)

router = APIRouter(prefix="/withdrawals", tags=["withdrawals"])


class WithdrawalCreate(BaseModel):
    amount_minor_units: int = Field(..., gt=0)
    reference: str | None = None


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_withdrawal_route(
    body: WithdrawalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return request_withdrawal(db, current_user.id, body.amount_minor_units, body.reference)
    except InsufficientFundsError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except InvalidAmountError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
