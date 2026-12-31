import os

_DB = "/tmp/payita_withdrawals_test.db"
if os.path.exists(_DB):
    os.remove(_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
os.environ.setdefault("SECRET_KEY", "withdrawals-test-secret")
os.environ.setdefault("ALGORITHM", "HS256")

import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, SessionLocal, engine
from app.models import user, wallet, transaction, savings  # noqa: F401
from app.models.user import User
from app.services.wallet_service import get_or_create_wallet
from app.main import app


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


def _token(client, email="wd@example.com", pw="pw12345"):
    r = client.post("/auth/register", json={"email": email, "password": pw})
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _fund(email, amount):
    db = SessionLocal()
    try:
        u = db.query(User).filter_by(email=email).first()
        w = get_or_create_wallet(db, u.id)
        w.balance_minor_units = amount
        db.commit()
    finally:
        db.close()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_withdrawal_requires_auth(client):
    r = client.post("/withdrawals", json={"amount_minor_units": 100})
    assert r.status_code == 401


def test_successful_withdrawal_debits_wallet(client):
    email = "wd_ok@example.com"
    token = _token(client, email)
    _fund(email, 10000)

    r = client.post(
        "/withdrawals",
        json={"amount_minor_units": 4000},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["type"] == "withdrawal"
    assert body["amount_minor_units"] == 4000
    assert body["status"] == "completed"
    assert body["reference"].startswith("wd_")

    wallet = client.get("/wallet", headers=_auth(token)).json()
    assert wallet["balance_minor_units"] == 6000


def test_overdraft_rejected_and_balance_unchanged(client):
    email = "wd_over@example.com"
    token = _token(client, email)
    _fund(email, 1000)

    r = client.post(
        "/withdrawals",
        json={"amount_minor_units": 5000},
        headers=_auth(token),
    )
    assert r.status_code == 400, r.text

    wallet = client.get("/wallet", headers=_auth(token)).json()
    assert wallet["balance_minor_units"] == 1000


def test_idempotent_reference_debits_once(client):
    email = "wd_idem@example.com"
    token = _token(client, email)
    _fund(email, 9000)

    payload = {"amount_minor_units": 1000, "reference": "wd_fixed_1"}
    r1 = client.post("/withdrawals", json=payload, headers=_auth(token))
    assert r1.status_code == 201, r1.text
    r2 = client.post("/withdrawals", json=payload, headers=_auth(token))
    assert r2.status_code == 201, r2.text

    first = r1.json()
    second = r2.json()
    assert first["id"] == second["id"]
    assert first["reference"] == "wd_fixed_1"
    assert second["reference"] == "wd_fixed_1"

    wallet = client.get("/wallet", headers=_auth(token)).json()
    assert wallet["balance_minor_units"] == 8000


def test_negative_amount_rejected_with_422(client):
    email = "wd_neg@example.com"
    token = _token(client, email)

    r = client.post(
        "/withdrawals",
        json={"amount_minor_units": -100},
        headers=_auth(token),
    )
    assert r.status_code == 422, r.text
