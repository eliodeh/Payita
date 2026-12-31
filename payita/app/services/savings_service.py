"""Savings goals business logic."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.savings import Savings


class InvalidAmountError(Exception):
    pass


class GoalNotFoundError(Exception):
    pass


def create_goal(db: Session, user_id: int, goal_name: str,
                 target_amount_minor_units: int, currency: str = "NGN") -> Savings:
    if target_amount_minor_units <= 0:
        raise InvalidAmountError("target must be a positive integer")
    goal = Savings(
        user_id=user_id,
        goal_name=goal_name,
        target_amount_minor_units=target_amount_minor_units,
        current_amount_minor_units=0,
        currency=currency,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


def list_goals(db: Session, user_id: int) -> list[Savings]:
    return list(db.scalars(
        select(Savings).where(Savings.user_id == user_id).order_by(Savings.id)
    ))


def get_goal(db: Session, user_id: int, goal_id: int) -> Savings | None:
    return db.scalar(select(Savings).where(Savings.id == goal_id, Savings.user_id == user_id))


def contribute(db: Session, user_id: int, goal_id: int, amount_minor_units: int) -> Savings:
    if amount_minor_units <= 0:
        raise InvalidAmountError("contribution must be a positive integer")
    goal = get_goal(db, user_id, goal_id)
    if goal is None:
        raise GoalNotFoundError("savings goal not found")
    goal.current_amount_minor_units += amount_minor_units
    db.commit()
    db.refresh(goal)
    return goal
