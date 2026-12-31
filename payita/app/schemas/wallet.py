"""Pydantic schemas for Wallet."""

from pydantic import BaseModel


class WalletRead(BaseModel):
    id: int
    balance_minor_units: int
    currency: str

    class Config:
        from_attributes = True
