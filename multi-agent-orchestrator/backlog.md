# Feature Backlog

This is the human/Planner-owned planning table for Payita. It is kept in a separate file because the orchestrator's strict `status` reader (`internal/coordination/observation.go`) only accepts 5- or 7-column tables inside `agentmeeting.md`; this richer 8-column table is for planning and is not parsed as operational state.

Workers: read this file for the next eligible `Unclaimed` task.

| # | Feature | Scope | Status | Claimed By | Depends On | Acceptance Criteria | Validation |
|---|---|---|---|---|---|---|---|
| 1 | project-scaffold | requirements.txt, .env.example, .gitignore, payita/app/__init__.py, payita/app/main.py | Done (merged to main) | Worker-A-20261231-2d041aff | - | FastAPI app initializes; health endpoint returns 200; dependencies install cleanly | `pip install -r requirements.txt && python -c "from app.main import app; print(app)"` |
| 2 | database-config | payita/app/database/, payita/app/core/config.py, alembic.ini, alembic/ | Done (merged to main) | Worker-B-20261231-f0c91015 | 1 | SQLAlchemy engine/session configured; Alembic migrations initialize; DATABASE_URL loads from env via pydantic-settings | `alembic upgrade head && pytest tests/test_database_config.py` |
| 3 | data-models | payita/app/models/ (User, Wallet, Transaction, Savings), payita/app/schemas/ | Done (merged to main) | Worker-C-20261231-f8c3e2b3 | 2 | SQLAlchemy models defined; Pydantic request/response schemas; Alembic autogenerate produces migrations | `alembic revision --autogenerate && pytest tests/test_models.py` |
| 4 | auth | payita/app/api/routes/auth.py, payita/app/services/auth_service.py, payita/app/core/security.py | Done (merged to main) | Worker-A-20261231-6fe616f8 | 3 | User registration/login with Argon2 password hashing and JWT tokens; protected routes require valid token | `pytest tests/test_auth.py` |
| 5 | wallet | payita/app/api/routes/wallet.py, payita/app/services/wallet_service.py | Done (merged to main) | Worker-B-20261231-42b33ebf | 3, 4 | View wallet balance and details; balance stored as integer minor units (mock) | `pytest tests/test_wallet.py` |
| 6 | deposits | payita/app/api/routes/deposits.py, payita/app/services/deposit_service.py | Done (merged to main) | Worker-D-20261231-d0bc89d0 | 5 | Record and process deposits; mock balance crediting; payment provider sandbox integration point | `pytest tests/test_deposits.py` |
| 7 | withdrawals | payita/app/api/routes/withdrawals.py, payita/app/services/withdrawal_service.py | Done (merged to main) | Worker-E-20261231-ea63cf12 | 5 | Request and track withdrawals; sufficient-balance check; mock balance deduction | `pytest tests/test_withdrawals.py` |
| 8 | savings | payita/app/api/routes/savings.py, payita/app/services/savings_service.py | Done (merged to main) | Worker-F-20261231-d27c34cf | 5 | Create and manage savings accounts/goals; track savings activity | `pytest tests/test_savings.py` |
| 9 | transactions | payita/app/api/routes/transactions.py, payita/app/services/transaction_service.py | Done (merged to main) | Worker-G-20261231-9333abe6 | 3, 5 | View wallet and savings activity; auditable transaction records | `pytest tests/test_transactions.py` |
| 10 | api-docs | payita/app/main.py (docs config), tests/test_api_docs.py | Done (merged to main) | Worker-H-20261231-faa2069c | 4, 5, 6, 7, 8, 9 | FastAPI interactive docs at /docs; OpenAPI schema at /openapi.json; all endpoints documented | `curl /docs && curl /openapi.json && pytest tests/test_api_docs.py` |
| 11 | deployment-config | Dockerfile, render.yaml, vercel.json, payita/frontend/ (HTML/CSS/JS placeholder) | Done (merged to main) | Worker-I-20261231-63ba7efe | 10 | Docker image builds; Render backend config valid; Vercel frontend config valid | `docker build -t payita:dev . && test -f render.yaml && test -f vercel.json` |

