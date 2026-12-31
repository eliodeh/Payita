"""Pydantic schemas for Savings."""

from pydantic import BaseModel


class SavingsRead(BaseModel):
    id: int
    goal_name: str
    target_amount_minor_units: int
    current_amount_minor_units: int
    currency: str
    is_active: bool

    class Config:
        from_attributes = True
