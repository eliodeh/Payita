import os

_DB = "/tmp/payita_wallet_test.db"
if os.path.exists(_DB):
    os.remove(_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
os.environ.setdefault("SECRET_KEY", "wallet-test-secret")
os.environ.setdefault("ALGORITHM", "HS256")

import pytest
from fastapi.testclient import TestClient
from app.database.session import Base, engine
from app.models import user, wallet, transaction, savings  # noqa: F401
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


def _token(client, email="w@example.com", pw="pw12345"):
    r = client.post("/auth/register", json={"email": email, "password": pw})
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_wallet_requires_auth(client):
    assert client.get("/wallet").status_code == 401


def test_get_wallet_auto_creates_zero_balance(client):
    token = _token(client)
    r = client.get("/wallet", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["balance_minor_units"] == 0
    assert body["currency"] == "NGN"
    assert isinstance(body["id"], int)


def test_wallet_is_idempotent(client):
    token = _token(client)
    first = client.get("/wallet", headers={"Authorization": f"Bearer {token}"}).json()
    second = client.get("/wallet", headers={"Authorization": f"Bearer {token}"}).json()
    assert first["id"] == second["id"]


def test_users_have_separate_wallets(client):
    t1 = _token(client, "a@example.com")
    t2 = _token(client, "b@example.com")
    w1 = client.get("/wallet", headers={"Authorization": f"Bearer {t1}"}).json()
    w2 = client.get("/wallet", headers={"Authorization": f"Bearer {t2}"}).json()
    assert w1["id"] != w2["id"]
