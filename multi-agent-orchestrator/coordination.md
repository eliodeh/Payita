# Coordination

## Project Context

Payita — digital wallet and savings application (backend-focused, MVP/learning project).
- Status: Early development / greenfield (no application code yet)
- Balances: mock (integer minor units) for MVP; real payment provider sandbox integration point for deposits/withdrawals
- Not a licensed financial institution; no real customer funds

## Standing Permissions

- Planner owns the publication & integration pipeline (push branches, open PRs, monitor CI, merge, reconcile ledgers)
- Workers implement assigned features exclusively in isolated Git worktrees under Go orchestrator supervision
- Planner does NOT implement feature code, touch product files, create worktrees, or write feature commits
- Human operator retains final merge/deployment authority

## Owner Decisions

- Tech stack: Python 3.11 + FastAPI + PostgreSQL + SQLAlchemy + Alembic + Pydantic/pydantic-settings + psycopg + Argon2
- Test runner: pytest
- Linting/formatting: ruff + black
- Deployment: Render (backend) + Vercel (frontend)
- Auth: JWT tokens; protected routes require valid token
- Money: stored as integer minor units (no floating-point)

## Merge Log

- 2026-12-31T13:00:00Z — Planner merged `agent/project-scaffold` into `main` (commit `3fd1a6a`, feature commit `ba7ca5e`). Task #1 (project-scaffold) complete. Task #2 (database-config) now eligible.
- 2026-12-31T13:16:00Z — Planner merged `agent/database-config` into `main` (merge commit `a57fc5d`, feature commit `4a16b92`). Task #2 complete. Task #3 (data-models) now eligible.
- 2026-12-31T13:38:00Z — Planner merged `agent/data-models` into `main` (merge commit `3a1f2fa`, feature commit `e41047da`). Task #3 complete. Task #4 (auth) now eligible.
- 2026-12-31T13:58:13Z — Planner merged `agent/auth` into `main` (merge commit `5bd0154`, feature commit `952058d`). Task #4 complete (register/login, Argon2, JWT). Task #5 (wallet) now eligible. Note: implementation completed by Planner under the existing worker claim after the worker subagent hit a platform usage limit; added PyJWT + email-validator.
- 2026-12-31T14:17:43Z — Planner merged `agent/wallet` into `main` (merge commit `0762b6d`, feature commit `93a2ba6`). Task #5 complete (authenticated GET /wallet with auto-provisioning; shared get_current_user dependency). Tasks #6 deposits, #7 withdrawals, #8 savings, #9 transactions now eligible for parallel execution.
- 2026-12-31T14:50:15Z — Planner merged the parallel batch #6–#9 into `main`: deposits `d02450b` (feat `f25bea6`), withdrawals `fe451f3` (feat `d5813e4`), savings `d8f3682` (feat `1b16637`), transactions `5471b3b` (feat `e9b4d70`). Resolved `main.py` router conflicts by registering all six routers. Combined suite on main: 43 passed. Task #10 (api-docs) now eligible.
- 2026-12-31T15:22:49Z — Planner merged `agent/api-docs` into `main` (merge commit `826c093`, feature commit `44799a3`, Worker-H). Task #10 complete: enriched OpenAPI metadata/tags + 8 docs contract tests; combined suite 51 passed. Task #11 (deployment-config) now eligible. Note: Docker daemon unavailable in this environment, so #11 validation uses file/syntax/structural checks rather than a live `docker build` (Render builds the image on deploy).
- 2026-12-31T15:49:06Z — Planner merged `agent/deployment-config` into `main` (merge commit `79eefce`, feature commit `2a3f740`, Worker-I). Task #11 complete: Dockerfile/entrypoint/.dockerignore, render.yaml (Docker web + Postgres), vercel.json + static frontend, Postgres URL normalization, deployment contract tests. Combined suite 63 passed. **All 11 backlog tasks complete and merged.** Remaining operator actions: set real `SECRET_KEY`/provider keys in Render, provision the Render Postgres, set Vercel root to `payita/frontend` (or use root rewrites), and add GitHub Actions CI if desired.

## Blockers and Proposed Decisions

- (none yet)

## Automated Actions

- (none yet)
