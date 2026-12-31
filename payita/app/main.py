"""Payita — Digital Wallet and Savings Application API.

FastAPI backend for managing user accounts, wallet balances, deposits,
withdrawals, savings goals, and transaction history.
"""

from fastapi import FastAPI

from app.api.routes.auth import router as auth_router
from app.api.routes.deposits import router as deposits_router
from app.api.routes.savings import router as savings_router
from app.api.routes.transactions import router as transactions_router
from app.api.routes.wallet import router as wallet_router
from app.api.routes.withdrawals import router as withdrawals_router

app = FastAPI(
    title="Payita API",
    description="Digital wallet and savings application backend",
    version="0.1.0",
)

app.include_router(auth_router)
app.include_router(wallet_router)
app.include_router(deposits_router)
app.include_router(withdrawals_router)
app.include_router(transactions_router)
app.include_router(savings_router)


@app.get("/health", status_code=200)
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/")
def root() -> dict[str, str]:
    """API root."""
    return {"message": "Welcome to Payita API", "docs": "/docs"}
