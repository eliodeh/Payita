"""Tests for the authentication feature (Task #4).

The environment variables are set *before* any ``app.*`` import because
``app.core.config.settings`` is instantiated at import time. A temp-file
SQLite database is used so the schema survives across the TestClient's
worker threads.
"""

import os

_DB_PATH = "/tmp/payita_auth_test.db"
if os.path.exists(_DB_PATH):
    os.remove(_DB_PATH)

os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH}"
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.session import Base, engine  # noqa: E402

# Import every model so all tables and relationship mappers register.
from app.models import user as _user_model  # noqa: E402,F401
from app.models import wallet as _wallet_model  # noqa: E402,F401
from app.models import transaction as _tx_model  # noqa: E402,F401
from app.models import savings as _savings_model  # noqa: E402,F401

from app.main import app  # noqa: E402
from app.core.security import (  # noqa: E402
    create_access_token,
    decode_access_token,
    get_password_hash,
    verify_password,
)


@pytest.fixture(autouse=True)
def reset_database():
    """Recreate the full schema before each test for isolation."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def _register(client: TestClient, email: str = "ada@example.com", password: str = "correct horse"):
    return client.post(
        "/auth/register", json={"email": email, "password": password}
    )


def test_register_success(client: TestClient):
    resp = _register(client)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == "ada@example.com"
    assert body["is_active"] is True
    assert "id" in body
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_conflicts(client: TestClient):
    assert _register(client).status_code == 201
    second = _register(client)
    assert second.status_code == 409
    assert "already registered" in second.json()["detail"].lower()


def test_login_success_returns_token(client: TestClient):
    _register(client)
    resp = client.post(
        "/auth/login",
        json={"email": "ada@example.com", "password": "correct horse"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["token_type"] == "bearer"
    token = body["access_token"]
    assert isinstance(token, str) and token.count(".") == 2

    # The token must decode back to the registered user's id.
    user_id = decode_access_token(token)
    assert user_id is not None
    assert user_id.isdigit()


def test_login_wrong_password_unauthorized(client: TestClient):
    _register(client)
    resp = client.post(
        "/auth/login",
        json={"email": "ada@example.com", "password": "wrong password"},
    )
    assert resp.status_code == 401


def test_login_unknown_email_unauthorized(client: TestClient):
    resp = client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "whatever"},
    )
    assert resp.status_code == 401


def test_invalid_token_is_rejected():
    assert decode_access_token("not-a-valid-jwt") is None
    assert decode_access_token("a.b.c") is None


def test_token_round_trip():
    token = create_access_token(subject=42)
    assert decode_access_token(token) == "42"


def test_password_hashing_round_trip():
    hashed = get_password_hash("s3cret!")
    assert hashed != "s3cret!"
    assert verify_password("s3cret!", hashed) is True
    assert verify_password("wrong", hashed) is False
