#!/bin/sh
set -e

echo "Ensuring database schema (MVP create_all)..."
python - <<'PY'
from app.database.session import Base, engine
import app.models.user  # noqa: F401
import app.models.wallet  # noqa: F401
import app.models.transaction  # noqa: F401
import app.models.savings  # noqa: F401
Base.metadata.create_all(bind=engine)
print("schema ready")
PY

echo "Starting uvicorn on port ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
