"""Tests for the deposits feature (Task #6).

Env vars are set *before* any ``app.*`` import because
``app.core.config.settings`` is instantiated at import time. A temp-file
SQLite database is used so the schema survives across the TestClient's
worker threads. The real app, register/login flow and JWT auth are used.
"""

import os

_DB = "/tmp/payita_deposits_test.db"
if os.path.exists(_DB):
    os.remove(_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
os.environ.setdefault("SECRET_KEY", "deposits-test-secret")
os.environ.setdefault("ALGORITHM", "HS256")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.session import Base, engine  # noqa: E402

# Import every model so all tables and relationship mappers register.
from app.models import user, wallet, transaction, savings  # noqa: E402,F401
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _token(client, email="dep@example.com", pw="pw12345"):
    r = client.post("/auth/register", json={"email": email, "password": pw})
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_deposit_requires_auth(client):
    r = client.post("/deposits", json={"amount_minor_units": 5000})
    assert r.status_code == 401


def test_create_deposit_returns_completed_transaction(client):
    token = _token(client)
    r = client.post(
        "/deposits",
        json={"amount_minor_units": 5000},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["amount_minor_units"] == 5000
    assert body["type"] == "deposit"
    assert body["status"] == "completed"
    assert isinstance(body["reference"], str) and body["reference"]
    assert isinstance(body["id"], int)


def test_deposit_credits_wallet_balance(client):
    token = _token(client)
    r = client.post(
        "/deposits",
        json={"amount_minor_units": 5000},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text

    w = client.get("/wallet", headers=_auth(token))
    assert w.status_code == 200, w.text
    assert w.json()["balance_minor_units"] == 5000


def test_deposit_idempotent_same_reference_credits_once(client):
    token = _token(client)
    payload = {"amount_minor_units": 3000, "reference": "dep_fixed_123"}

    first = client.post("/deposits", json=payload, headers=_auth(token))
    assert first.status_code == 201, first.text
    second = client.post("/deposits", json=payload, headers=_auth(token))
    assert second.status_code == 201, second.text

    # Replayed reference returns the original transaction, not a new one.
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["reference"] == "dep_fixed_123"
    assert second.json()["reference"] == "dep_fixed_123"

    w = client.get("/wallet", headers=_auth(token))
    assert w.status_code == 200, w.text
    assert w.json()["balance_minor_units"] == 3000


@pytest.mark.parametrize("bad_amount", [0, -100])
def test_deposit_rejects_non_positive_amount(client, bad_amount):
    token = _token(client)
    r = client.post(
        "/deposits",
        json={"amount_minor_units": bad_amount},
        headers=_auth(token),
    )
    assert r.status_code == 422, r.text
