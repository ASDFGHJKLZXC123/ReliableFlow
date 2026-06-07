# ReliableFlow — Background Jobs & Webhook Delivery Platform

ReliableFlow is a planned backend platform for submitting background jobs, processing them asynchronously, delivering signed webhooks, retrying failures safely, inspecting delivery attempts, replaying dead-letter jobs, and monitoring queue health.

**Current state — Capstone 0 complete:** The API foundation is in place: FastAPI service, `/health/live` and `/health/ready` endpoints, PostgreSQL and Redis connectivity checks, Alembic configuration, Docker Compose backing-service definitions, Makefile commands, and project tooling. Job submission, worker processing, webhook delivery, idempotency, scheduling, and authentication are all planned for Capstone 1 and later.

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

## Running Local Checks (Capstone 0)

**Option A — local dev (API only, Postgres + Redis via Compose)**

```bash
cp .env.example .env
docker compose up -d postgres redis   # start backing services only
make dev                               # run API on :8000 with hot-reload
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```

**Option B — full Compose stack**

```bash
make compose-up
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
make compose-down
```

> Note: `worker` and `scheduler` are placeholder service definitions in Capstone 0. They start and exit immediately but perform no functional worker or scheduler work; full implementation arrives in a future capstone.

**Run tests and linting**

```bash
uv sync --group dev
make test    # pytest
make lint    # ruff check
```

## Planned Next Capstone

**Capstone 1 — Workspace, API-Key Auth, and Job API**

- `workspaces` and `api_keys` database tables and Alembic migration
- API-key generation (hash-only storage, show raw key once)
- `jobs` and `job_attempts` tables
- Job creation, list, detail, cancel, and retry endpoints
- Centralized job state machine (`pending → running → succeeded / failed → dead_letter`)
- Unit tests for valid and invalid state transitions

## Delivery Guarantee (Planned)

ReliableFlow will target retry-safe, idempotent webhook delivery — not true exactly-once delivery.

## Milestones Overview

| Capstone | Scope |
|---|---|
| 0 ✅ | API foundation: FastAPI, health endpoints, Postgres/Redis checks, tooling |
| 1 | Workspace + API-key auth, job API, state machine |
| 2 | Worker processing, retry/backoff, dead-letter queue |
| 3 | Webhook endpoint management, signed webhook delivery |
| 4 | Idempotency keys, scheduler service |
| 5 | Observability, structured logs, metrics summary, debugging docs |
| 6 | Docker Compose finalization, GitHub Actions CI, portfolio polish |
