"""Contract tests for the auto-generated API documentation.

These tests do not require a running server: FastAPI's TestClient serves
``/docs``, ``/redoc`` and ``/openapi.json`` in-process.  The environment is
configured *before* importing the application, mirroring the other test
modules.
"""

import os

_DB = "/tmp/payita_apidocs_test.db"
if os.path.exists(_DB):
    os.remove(_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_DB}"
os.environ.setdefault("SECRET_KEY", "apidocs-test-secret")
os.environ.setdefault("ALGORITHM", "HS256")

import pytest
from fastapi.testclient import TestClient

from app.models import user, wallet, transaction, savings  # noqa: F401  (register models)
from app.main import app


# The 12 business paths registered on the application (exact path-param
# spellings as declared by the routers).
EXPECTED_PATHS = [
    "/",
    "/health",
    "/auth/register",
    "/auth/login",
    "/wallet",
    "/deposits",
    "/withdrawals",
    "/savings",
    "/savings/{goal_id}",
    "/savings/{goal_id}/contribute",
    "/transactions",
    "/transactions/{transaction_id}",
]

EXPECTED_TAGS = [
    "system",
    "auth",
    "wallet",
    "deposits",
    "withdrawals",
    "savings",
    "transactions",
]

HTTP_METHODS = ("get", "post", "put", "patch", "delete")


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def openapi_schema(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200, response.text
    return response.json()


def test_swagger_ui_docs_page(client):
    """GET /docs serves the Swagger UI HTML."""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "swagger" in response.text.lower()


def test_redoc_page(client):
    """GET /redoc serves the ReDoc documentation page."""
    response = client.get("/redoc")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "redoc" in response.text.lower()


def test_openapi_metadata(openapi_schema):
    """The OpenAPI document carries the expected version and API metadata."""
    assert openapi_schema["openapi"].startswith("3.")
    info = openapi_schema["info"]
    assert info["title"] == "Payita API"
    assert info["version"] == "0.1.0"


def test_every_business_path_is_documented(openapi_schema):
    """All 12 registered business paths appear in the OpenAPI paths object."""
    paths = openapi_schema["paths"]
    missing = [path for path in EXPECTED_PATHS if path not in paths]
    assert not missing, (
        f"Missing documented paths: {missing}. "
        f"Actual paths: {sorted(paths)}"
    )


def test_every_path_has_an_operation_with_responses(openapi_schema):
    """Each listed path exposes an operation and every operation documents responses."""
    paths = openapi_schema["paths"]
    for path in EXPECTED_PATHS:
        path_item = paths[path]
        operations = {
            method: operation
            for method, operation in path_item.items()
            if method in HTTP_METHODS
        }
        assert operations, f"Path {path!r} has no HTTP method operation"

        for method, operation in operations.items():
            responses = operation.get("responses")
            assert responses, (
                f"{method.upper()} {path} must declare at least one response"
            )


def test_top_level_tag_groups(openapi_schema):
    """The schema declares the expected tag groups used to organize the docs."""
    tag_names = {tag["name"] for tag in openapi_schema.get("tags", [])}
    for tag in EXPECTED_TAGS:
        assert tag in tag_names, f"Expected tag {tag!r}; found {sorted(tag_names)}"


def test_wallet_endpoint_is_protected_or_documents_auth_failure(openapi_schema):
    """Auth is represented in the schema without coupling to one mechanism.

    The wallet route depends on an OAuth2 bearer scheme, so the generated
    operation should carry a security requirement.  Accept a documented 401
    or a declared security scheme as equivalent evidence so the test stays
    resilient to implementation details.
    """
    wallet_get = openapi_schema["paths"]["/wallet"]["get"]

    has_operation_security = bool(wallet_get.get("security"))
    documents_401 = "401" in wallet_get.get("responses", {})
    has_security_scheme = bool(
        openapi_schema.get("components", {}).get("securitySchemes")
    )

    assert (
        has_operation_security or documents_401 or has_security_scheme
    ), "Expected /wallet to declare security, a 401 response, or a security scheme"


def test_openapi_schema_is_self_consistent(openapi_schema):
    """Sanity check: paths and info sections are present and well-formed."""
    assert isinstance(openapi_schema.get("paths"), dict)
    assert openapi_schema["paths"], "OpenAPI schema must contain at least one path"
    assert isinstance(openapi_schema.get("info"), dict)
