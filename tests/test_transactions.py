import os

_DB = "/tmp/payita_transactions_test.db"
if os.path.exists(_DB):
    os.remove(_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
os.environ.setdefault("SECRET_KEY", "transactions-test-secret")
os.environ.setdefault("ALGORITHM", "HS256")

import pytest
from fastapi.testclient import TestClient

from app.database.session import Base, SessionLocal, engine
from app.models import user, wallet, transaction, savings  # noqa: F401
from app.models.user import User
from app.models.wallet import Wallet
from app.models.transaction import Transaction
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


def _token(client, email, pw="pw12345"):
    r = client.post("/auth/register", json={"email": email, "password": pw})
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _seed(email, rows):
    """Create a wallet + transaction rows for an already-registered user.

    ``rows`` is a list of ``(amount_minor_units, type, reference)`` tuples.
    Returns a ``{reference: transaction_id}`` mapping for the seeded rows.
    """
    db = SessionLocal()
    try:
        u = db.query(User).filter_by(email=email).first()
        assert u is not None, f"seed user {email!r} must be registered before seeding"
        w = Wallet(user_id=u.id, balance_minor_units=0, currency="NGN")
        db.add(w)
        db.commit()
        db.refresh(w)

        created = []
        for amount, ttype, ref in rows:
            tx = Transaction(
                wallet_id=w.id,
                user_id=u.id,
                amount_minor_units=amount,
                type=ttype,
                status="completed",
                reference=ref,
            )
            db.add(tx)
            created.append(tx)
        db.commit()
        for tx in created:
            db.refresh(tx)
        return {tx.reference: tx.id for tx in created}
    finally:
        db.close()


def _setup_two_users(client):
    """Register two users and seed each with transactions.

    user1: deposit tx_dep_1 then withdrawal tx_wd_1 (insertion order).
    user2: a single deposit tx_other_1.
    """
    t1 = _token(client, "u1@example.com")
    t2 = _token(client, "u2@example.com")
    ids1 = _seed(
        "u1@example.com",
        [
            (5000, "deposit", "tx_dep_1"),
            (1500, "withdrawal", "tx_wd_1"),
        ],
    )
    ids2 = _seed(
        "u2@example.com",
        [
            (2500, "deposit", "tx_other_1"),
        ],
    )
    return t1, t2, ids1, ids2


def test_list_transactions_requires_auth(client):
    r = client.get("/transactions")
    assert r.status_code == 401


def test_list_transactions_scoped_and_newest_first(client):
    t1, t2, ids1, ids2 = _setup_two_users(client)

    r = client.get("/transactions", headers=_auth(t1))
    assert r.status_code == 200, r.text
    items = r.json()

    # user1 sees exactly their two rows; user2's row is excluded.
    assert len(items) == 2
    refs = [item["reference"] for item in items]
    # Insertion order was deposit then withdrawal; highest id (newest) first.
    assert refs == ["tx_wd_1", "tx_dep_1"]
    assert "tx_other_1" not in refs

    by_ref = {item["reference"]: item for item in items}
    assert set(by_ref["tx_dep_1"].keys()) == {
        "id",
        "amount_minor_units",
        "type",
        "status",
        "reference",
    }
    assert by_ref["tx_dep_1"]["amount_minor_units"] == 5000
    assert by_ref["tx_dep_1"]["type"] == "deposit"
    assert by_ref["tx_dep_1"]["status"] == "completed"
    assert by_ref["tx_wd_1"]["amount_minor_units"] == 1500
    assert by_ref["tx_wd_1"]["type"] == "withdrawal"
    assert by_ref["tx_wd_1"]["status"] == "completed"


def test_list_transactions_filter_by_type(client):
    t1, t2, ids1, ids2 = _setup_two_users(client)

    r = client.get(
        "/transactions", params={"type": "deposit"}, headers=_auth(t1)
    )
    assert r.status_code == 200, r.text
    items = r.json()
    assert len(items) == 1
    assert items[0]["type"] == "deposit"
    assert items[0]["reference"] == "tx_dep_1"


def test_get_own_transaction(client):
    t1, t2, ids1, ids2 = _setup_two_users(client)

    tx_id = ids1["tx_dep_1"]
    r = client.get(f"/transactions/{tx_id}", headers=_auth(t1))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == tx_id
    assert body["reference"] == "tx_dep_1"
    assert body["type"] == "deposit"
    assert body["amount_minor_units"] == 5000
    assert body["status"] == "completed"


def test_get_other_users_transaction_is_404(client):
    t1, t2, ids1, ids2 = _setup_two_users(client)

    other_id = ids2["tx_other_1"]
    r = client.get(f"/transactions/{other_id}", headers=_auth(t1))
    assert r.status_code == 404
    assert r.json()["detail"] == "Transaction not found"


def test_get_missing_transaction_is_404(client):
    token = _token(client, "solo@example.com")
    r = client.get("/transactions/999999", headers=_auth(token))
    assert r.status_code == 404
    assert r.json()["detail"] == "Transaction not found"
