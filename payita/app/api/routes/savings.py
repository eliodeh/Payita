"""Savings goals routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.savings import SavingsRead
from app.services.savings_service import (
    GoalNotFoundError, InvalidAmountError, contribute, create_goal, get_goal, list_goals,
)

router = APIRouter(prefix="/savings", tags=["savings"])


class SavingsCreate(BaseModel):
    goal_name: str = Field(..., min_length=1, max_length=200)
    target_amount_minor_units: int = Field(..., gt=0)
    currency: str = "NGN"


class ContributionCreate(BaseModel):
    amount_minor_units: int = Field(..., gt=0)


@router.post("", response_model=SavingsRead, status_code=status.HTTP_201_CREATED)
def create_savings(body: SavingsCreate, current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    try:
        return create_goal(db, current_user.id, body.goal_name,
                           body.target_amount_minor_units, body.currency)
    except InvalidAmountError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[SavingsRead])
def list_savings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list_goals(db, current_user.id)


@router.get("/{goal_id}", response_model=SavingsRead)
def get_savings(goal_id: int, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    goal = get_goal(db, current_user.id, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="Savings goal not found")
    return goal


@router.post("/{goal_id}/contribute", response_model=SavingsRead)
def contribute_savings(goal_id: int, body: ContributionCreate,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    try:
        return contribute(db, current_user.id, goal_id, body.amount_minor_units)
    except GoalNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InvalidAmountError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
