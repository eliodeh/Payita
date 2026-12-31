"""Deployment configuration contract tests (Task #11).

These tests are intentionally file-based. They validate the Docker, Render and
Vercel deployment artifacts, the static frontend shell and the database URL
normalization without importing the FastAPI application or connecting to a
database.
"""

from __future__ import annotations

import json
import stat
from pathlib import Path

import yaml

# tests/ -> repository / worktree root
ROOT = Path(__file__).resolve().parents[1]


def _read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


# --------------------------------------------------------------------------- #
# Dockerfile
# --------------------------------------------------------------------------- #


def test_dockerfile_contract():
    dockerfile = ROOT / "Dockerfile"
    assert dockerfile.is_file(), "Dockerfile must exist at the repository root"
    text = dockerfile.read_text(encoding="utf-8")

    assert "FROM python:3.11" in text
    assert "uvicorn app.main:app" in text
    assert "ENTRYPOINT" in text
    assert "EXPOSE 8000" in text


def test_dockerfile_copy_sources_exist():
    """Every path the Dockerfile COPYs from the build context must exist."""
    for relative in (
        "requirements.txt",
        "payita",
        "alembic.ini",
        "alembic",
        "entrypoint.sh",
    ):
        assert (ROOT / relative).exists(), f"Dockerfile COPY source missing: {relative}"


# --------------------------------------------------------------------------- #
# entrypoint.sh
# --------------------------------------------------------------------------- #


def test_entrypoint_contract():
    entrypoint = ROOT / "entrypoint.sh"
    assert entrypoint.is_file(), "entrypoint.sh must exist at the repository root"
    text = entrypoint.read_text(encoding="utf-8")

    assert "create_all" in text
    assert "uvicorn app.main:app" in text
    assert "${PORT" in text


def test_entrypoint_is_executable():
    entrypoint = ROOT / "entrypoint.sh"
    assert entrypoint.is_file()
    mode = entrypoint.stat().st_mode
    assert mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH), (
        "entrypoint.sh must have an execute bit set"
    )


def test_entrypoint_model_imports_exist():
    """Model modules imported for create_all must exist under app/models."""
    entrypoint = _read("entrypoint.sh")
    models_dir = ROOT / "payita" / "app" / "models"

    for module in ("user", "wallet", "transaction", "savings"):
        assert f"app.models.{module}" in entrypoint
        assert (models_dir / f"{module}.py").is_file(), f"missing model module: {module}.py"


# --------------------------------------------------------------------------- #
# .dockerignore
# --------------------------------------------------------------------------- #


def test_dockerignore_contract():
    dockerignore = ROOT / ".dockerignore"
    assert dockerignore.is_file(), ".dockerignore must exist at the repository root"
    text = dockerignore.read_text(encoding="utf-8")

    assert ".agent-worktrees" in text
    assert ".git" in text


# --------------------------------------------------------------------------- #
# render.yaml (Render Blueprint)
# --------------------------------------------------------------------------- #


def test_render_blueprint_contract():
    render_path = ROOT / "render.yaml"
    assert render_path.is_file(), "render.yaml must exist at the repository root"

    blueprint = yaml.safe_load(render_path.read_text(encoding="utf-8"))
    assert isinstance(blueprint, dict), "render.yaml must parse to a mapping"

    services = blueprint.get("services") or []
    web_services = [
        service
        for service in services
        if isinstance(service, dict) and service.get("type") == "web"
    ]
    assert web_services, "render.yaml must define a web service"

    web = web_services[0]
    assert web.get("runtime") == "docker"
    assert web.get("healthCheckPath") == "/health"

    databases = blueprint.get("databases") or []
    assert any(
        isinstance(database, dict) and database.get("name") == "payita-db"
        for database in databases
    ), "render.yaml must define the payita-db database"

    env_vars = {
        variable.get("key"): variable
        for variable in web.get("envVars", [])
        if isinstance(variable, dict) and variable.get("key")
    }

    database_url = env_vars.get("DATABASE_URL")
    assert database_url is not None, "DATABASE_URL must be declared on the web service"
    from_database = database_url.get("fromDatabase") or {}
    assert from_database.get("name") == "payita-db"
    assert from_database.get("property") == "connectionString"

    secret_key = env_vars.get("SECRET_KEY")
    assert secret_key is not None, "SECRET_KEY must be declared on the web service"
    assert secret_key.get("generateValue") is True


# --------------------------------------------------------------------------- #
# vercel.json
# --------------------------------------------------------------------------- #


def test_vercel_config_contract():
    vercel_path = ROOT / "vercel.json"
    assert vercel_path.is_file(), "vercel.json must exist at the repository root"

    config = json.loads(vercel_path.read_text(encoding="utf-8"))
    assert isinstance(config, dict), "vercel.json must parse to an object"

    rewrites = config.get("rewrites")
    assert isinstance(rewrites, list) and rewrites, "vercel.json must declare rewrites"

    root_rewrites = [
        rewrite
        for rewrite in rewrites
        if isinstance(rewrite, dict) and rewrite.get("source") == "/"
    ]
    assert root_rewrites, "a rewrite for the root path '/' must be declared"
    assert root_rewrites[0].get("destination") == "/payita/frontend/index.html"

    destinations = [
        rewrite.get("destination", "")
        for rewrite in rewrites
        if isinstance(rewrite, dict)
    ]
    assert "/payita/frontend/index.html" in destinations


# --------------------------------------------------------------------------- #
# Static frontend
# --------------------------------------------------------------------------- #


def test_frontend_index_contract():
    index_path = ROOT / "payita" / "frontend" / "index.html"
    assert index_path.is_file(), "frontend index.html must exist"
    html = index_path.read_text(encoding="utf-8")

    assert "<title>Payita</title>" in html
    assert "<h1" in html
    assert "Payita" in html

    # Required asset references.
    assert 'href="/static/css/styles.css"' in html
    assert 'src="/static/js/app.js"' in html
    assert "styles.css" in html
    assert "app.js" in html

    # Required navigation links.
    assert 'href="/docs"' in html
    assert 'href="/health"' in html

    # Required dashboard sections (placeholders are acceptable).
    for section in ("Wallet", "Deposit", "Withdraw", "Savings", "Transactions"):
        assert section in html, f"frontend must include a {section} section"

    # The JS health-status hook target should be present.
    assert 'id="api-status"' in html


def test_frontend_assets_exist():
    css_path = ROOT / "payita" / "frontend" / "static" / "css" / "styles.css"
    js_path = ROOT / "payita" / "frontend" / "static" / "js" / "app.js"

    assert css_path.is_file(), "styles.css must exist"
    assert js_path.is_file(), "app.js must exist"

    css = css_path.read_text(encoding="utf-8")
    assert ":root" in css, "styles.css should define CSS custom properties"
    assert "--color-primary" in css

    js = js_path.read_text(encoding="utf-8")
    assert "PAYITA_API_BASE" in js
    assert "/health" in js
    assert "try" in js and "catch" in js


# --------------------------------------------------------------------------- #
# Database URL normalization
# --------------------------------------------------------------------------- #


def test_session_database_url_normalization():
    session_path = ROOT / "payita" / "app" / "database" / "session.py"
    assert session_path.is_file()
    text = session_path.read_text(encoding="utf-8")

    # psycopg v3 requires the explicit postgresql+psycopg scheme.
    assert "postgresql+psycopg://" in text
    assert "def _normalize_database_url" in text
    assert 'url.startswith("postgres://")' in text
    assert 'url.startswith("postgresql://")' in text

    # Existing module surface must remain intact.
    assert "create_engine(" in text
    assert "SessionLocal" in text
    assert "declarative_base" in text
    assert "def get_db" in text


# --------------------------------------------------------------------------- #
# Requirements
# --------------------------------------------------------------------------- #


def test_requirements_file_present():
    requirements = ROOT / "requirements.txt"
    assert requirements.is_file(), "requirements.txt must exist at the repository root"
    assert requirements.read_text(encoding="utf-8").strip()
