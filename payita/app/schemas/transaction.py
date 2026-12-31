"""Pydantic schemas for Transaction."""

from pydantic import BaseModel


class TransactionRead(BaseModel):
    id: int
    amount_minor_units: int
    type: str
    status: str
    reference: str

    class Config:
        from_attributes = True
