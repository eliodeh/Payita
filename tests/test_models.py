"""Placeholder tests for data models."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.session import Base, engine
from app.models.user import User
from app.models.wallet import Wallet
from app.models.transaction import Transaction
from app.models.savings import Savings


def test_models_importable():
    """Verify all model classes can be imported."""
    assert User is not None
    assert Wallet is not None
    assert Transaction is not None
    assert Savings is not None


def test_tables_created():
    """Verify SQLAlchemy metadata contains all expected tables."""
    expected_tables = {"users", "wallets", "transactions", "savings"}
    actual_tables = set(Base.metadata.tables.keys())
    assert expected_tables.issubset(actual_tables), f"Missing tables: {expected_tables - actual_tables}"
