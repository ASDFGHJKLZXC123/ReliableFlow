# ReliableFlow — Background Jobs & Webhook Delivery Platform

ReliableFlow is a planned backend platform for submitting background jobs, processing them asynchronously, delivering signed webhooks, retrying failures safely, inspecting delivery attempts, replaying dead-letter jobs, and monitoring queue health.

**Current state — Capstone 1 complete and locked (v0.2-job-api):** Capstone 0 is locked (FastAPI foundation, health endpoints, Alembic config, Docker Compose, tooling). Capstone 1 is locked: `workspaces` and `api_keys` tables, SHA-256 API-key authentication (`X-Api-Key` header), `jobs` and `job_attempts` tables with `job_type`/`payload`/`idempotency_key`, `POST /api/v1/jobs`, `GET /api/v1/jobs` (with `?status=` filter), `GET /api/v1/jobs/{job_id}`, centralized job state transition service, functional seed and create_api_key scripts, and 45 passing tests. Worker processing, webhook delivery, scheduling, and observability are planned for later capstones.

The full build plan is in [BUILDING_PLAN.md](BUILDING_PLAN.md). Capstone progress is tracked in [docs/capstone_status.md](docs/capstone_status.md).

## Planned Stack

| Area | Tool |
|---|---|
| API framework | FastAPI, Python 3.13, Pydantic v2 |
| Database | PostgreSQL with SQLAlchemy async and Alembic |
| Cache / queue signal | Redis |
| Workers | Python worker and scheduler services |
| Testing | pytest, pytest-asyncio, concurrency and E2E tests |
| DevOps | Docker Compose, GitHub Actions |

## Running Local Checks (Capstone 1)

**Option A — local dev with live DB (Postgres + Redis via Compose)**

```bash
cp .env.example .env
docker compose up -d postgres redis   # start backing services only
uv run alembic upgrade head           # apply Capstone 1 migration
uv run python -m scripts.seed         # create demo workspace + print API key
make dev                               # run API on :8000 with hot-reload
```

**Run tests and linting (no live DB required — all mocked)**

```bash
uv sync --group dev
make test    # pytest — 45 tests
make lint    # ruff check
```

**Offline migration check (no DB required)**

```bash
uv run alembic upgrade head --sql
# Prints CREATE TABLE DDL for workspaces, api_keys, jobs, job_attempts
```

> Note: `worker` and `scheduler` are placeholder service definitions. They start and exit immediately but perform no functional work; implementation arrives in Capstone 2.

## Next Capstone

**Capstone 2 — Worker Processing and Retry System**

- Worker process that claims `pending` jobs and marks them `running → succeeded / failed`
- Retry/backoff logic and `failed → dead_letter` promotion
- `job_attempts` table population (table exists from Capstone 1 migration; worker populates it)
- Stuck-job recovery
- Concurrency safety (row-level locking with `FOR UPDATE SKIP LOCKED`)

## Delivery Guarantee (Planned)

ReliableFlow will target retry-safe, idempotent webhook delivery — not true exactly-once delivery.

## Milestones Overview

| Capstone | Scope |
|---|---|
| 0 ✅ | API foundation: FastAPI, health endpoints, Postgres/Redis checks, tooling |
| 1 ✅ | Workspace + API-key auth, job create/list/detail API, idempotency, state machine, 45 tests |
| 2 | Worker processing, retry/backoff, dead-letter queue |
| 3 | Webhook endpoint management, signed webhook delivery |
| 4 | Idempotency hardening, scheduler service |
| 5 | Observability, structured logs, metrics summary, debugging docs |
| 6 | Docker Compose finalization, GitHub Actions CI, portfolio polish |
