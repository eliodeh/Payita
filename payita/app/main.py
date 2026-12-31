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

tags_metadata = [
    {"name": "system", "description": "Root and health probes."},
    {"name": "auth", "description": "User registration, login, and JWT issuance."},
    {"name": "wallet", "description": "Wallet balance and details."},
    {"name": "deposits", "description": "Deposit processing (sandbox payment boundary)."},
    {"name": "withdrawals", "description": "Balance-checked withdrawals."},
    {"name": "savings", "description": "Savings goals and contributions."},
    {"name": "transactions", "description": "Read-only transaction history."},
]

app = FastAPI(
    title="Payita API",
    description=(
        "Payita is a digital wallet and savings backend (MVP/learning project). "
        "Money values are integer minor units; balances are mock with a sandbox "
        "payment-provider boundary. This is not a licensed financial service."
    ),
    version="0.1.0",
    openapi_tags=tags_metadata,
    contact={"name": "Payita Team"},
)

app.include_router(auth_router)
app.include_router(wallet_router)
app.include_router(deposits_router)
app.include_router(withdrawals_router)
app.include_router(transactions_router)
app.include_router(savings_router)


@app.get("/health", status_code=200, tags=["system"])
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    """API root."""
    return {"message": "Welcome to Payita API", "docs": "/docs"}
