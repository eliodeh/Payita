import os

_DB = "/tmp/payita_savings_test.db"
if os.path.exists(_DB):
    os.remove(_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
os.environ.setdefault("SECRET_KEY", "savings-test-secret")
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


def _token(client, email="saver@example.com", pw="pw12345"):
    r = client.post("/auth/register", json={"email": email, "password": pw})
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _create_goal(client, token, goal_name="Rent", target=50000, currency="NGN"):
    return client.post(
        "/savings",
        headers=_auth(token),
        json={
            "goal_name": goal_name,
            "target_amount_minor_units": target,
            "currency": currency,
        },
    )


# 1. Authentication required -------------------------------------------------

def test_savings_endpoints_require_auth(client):
    assert client.get("/savings").status_code == 401
    assert client.post(
        "/savings",
        json={"goal_name": "Rent", "target_amount_minor_units": 50000},
    ).status_code == 401


# 2. Create goal -------------------------------------------------------------

def test_create_goal_returns_201_with_defaults(client):
    token = _token(client)
    r = _create_goal(client, token)
    assert r.status_code == 201, r.text
    body = r.json()
    assert isinstance(body["id"], int)
    assert body["goal_name"] == "Rent"
    assert body["target_amount_minor_units"] == 50000
    assert body["current_amount_minor_units"] == 0
    assert body["currency"] == "NGN"
    assert body["is_active"] is True


# 3. List goals --------------------------------------------------------------

def test_list_goals_contains_created_goal(client):
    token = _token(client)
    created = _create_goal(client, token)
    assert created.status_code == 201, created.text
    goal_id = created.json()["id"]

    r = client.get("/savings", headers=_auth(token))
    assert r.status_code == 200, r.text
    goals = r.json()
    assert len(goals) == 1
    assert goals[0]["id"] == goal_id
    assert goals[0]["goal_name"] == "Rent"
    assert goals[0]["current_amount_minor_units"] == 0


# 4. Contributions accumulate ------------------------------------------------

def test_contribute_accumulates_balance(client):
    token = _token(client)
    goal_id = _create_goal(client, token).json()["id"]

    first = client.post(
        f"/savings/{goal_id}/contribute",
        headers=_auth(token),
        json={"amount_minor_units": 12000},
    )
    assert first.status_code == 200, first.text
    assert first.json()["current_amount_minor_units"] == 12000

    second = client.post(
        f"/savings/{goal_id}/contribute",
        headers=_auth(token),
        json={"amount_minor_units": 8000},
    )
    assert second.status_code == 200, second.text
    assert second.json()["current_amount_minor_units"] == 20000


# 5. Get single goal ---------------------------------------------------------

def test_get_goal_by_id_matches_state(client):
    token = _token(client)
    goal_id = _create_goal(client, token).json()["id"]
    contribution = client.post(
        f"/savings/{goal_id}/contribute",
        headers=_auth(token),
        json={"amount_minor_units": 12000},
    )
    assert contribution.status_code == 200, contribution.text

    r = client.get(f"/savings/{goal_id}", headers=_auth(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["id"] == goal_id
    assert body["goal_name"] == "Rent"
    assert body["target_amount_minor_units"] == 50000
    assert body["current_amount_minor_units"] == 12000
    assert body["currency"] == "NGN"
    assert body["is_active"] is True


# 6. Missing goal ------------------------------------------------------------

def test_get_missing_goal_returns_404(client):
    token = _token(client)
    r = client.get("/savings/999999", headers=_auth(token))
    assert r.status_code == 404


def test_contribute_to_missing_goal_returns_404(client):
    token = _token(client)
    r = client.post(
        "/savings/999999/contribute",
        headers=_auth(token),
        json={"amount_minor_units": 100},
    )
    assert r.status_code == 404


# 7. Cross-user isolation ----------------------------------------------------

def test_goals_are_isolated_between_users(client):
    owner_token = _token(client, "owner@example.com")
    other_token = _token(client, "intruder@example.com")

    goal_id = _create_goal(
        client, owner_token, goal_name="Owner Goal", target=70000
    ).json()["id"]

    # The other user cannot read the owner's goal.
    get_resp = client.get(f"/savings/{goal_id}", headers=_auth(other_token))
    assert get_resp.status_code == 404

    # The other user cannot contribute to the owner's goal.
    contribute_resp = client.post(
        f"/savings/{goal_id}/contribute",
        headers=_auth(other_token),
        json={"amount_minor_units": 500},
    )
    assert contribute_resp.status_code == 404

    # The other user's list does not contain the owner's goal.
    list_resp = client.get("/savings", headers=_auth(other_token))
    assert list_resp.status_code == 200
    assert list_resp.json() == []

    # The rejected contribution never mutated the owner's goal.
    owner_goal = client.get(
        f"/savings/{goal_id}", headers=_auth(owner_token)
    ).json()
    assert owner_goal["current_amount_minor_units"] == 0


# 8. Invalid input validation ------------------------------------------------

def test_invalid_target_amount_returns_422(client):
    token = _token(client)

    for bad_target in (0, -100):
        r = client.post(
            "/savings",
            headers=_auth(token),
            json={
                "goal_name": "Bad Goal",
                "target_amount_minor_units": bad_target,
            },
        )
        assert r.status_code == 422, (bad_target, r.text)

    goal_id = _create_goal(client, token).json()["id"]
    for bad_amount in (0, -50):
        r = client.post(
            f"/savings/{goal_id}/contribute",
            headers=_auth(token),
            json={"amount_minor_units": bad_amount},
        )
        assert r.status_code == 422, (bad_amount, r.text)


def test_empty_goal_name_returns_422(client):
    token = _token(client)
    r = client.post(
        "/savings",
        headers=_auth(token),
        json={"goal_name": "", "target_amount_minor_units": 1000},
    )
    assert r.status_code == 422
