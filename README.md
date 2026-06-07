# ReliableFlow — Background Jobs & Webhook Delivery Platform

ReliableFlow is a planned backend platform for submitting background jobs, processing them asynchronously, delivering signed webhooks, retrying failures safely, inspecting delivery attempts, replaying dead-letter jobs, and monitoring queue health.

**Current state — Capstone 2 locked (v0.3-worker-retry):** Capstone 0 is locked (FastAPI foundation, health endpoints, Alembic config, Docker Compose, tooling). Capstone 1 is locked (v0.2-job-api): `workspaces` and `api_keys` tables, SHA-256 API-key authentication (`X-Api-Key` header), `jobs` and `job_attempts` tables with `job_type`/`payload`/`idempotency_key`, `POST /api/v1/jobs`, `GET /api/v1/jobs` (with `?status=` filter), `GET /api/v1/jobs/{job_id}`, centralized job state transition service, functional seed and create_api_key scripts, and 45 tests. Capstone 2 is locked (v0.3-worker-retry): PostgreSQL row-lock job claiming (`SELECT … FOR UPDATE SKIP LOCKED`), four-step exponential backoff retry, dead-letter promotion, stuck-job recovery, graceful SIGTERM/SIGINT shutdown, and 35 new tests (80 total); final lock-gate passed (Halley PASS, 2026-06-06). **Caveats:** all worker tests use mocked async DB sessions — live `FOR UPDATE SKIP LOCKED` behavior is deferred to Capstone 6; migration DDL verified offline only; default job handlers are no-ops; recovery does not charge the attempt budget. Webhook delivery, scheduling, and observability are planned for later capstones.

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

## Running Local Checks (Capstone 2)

**Option A — local dev with live DB (Postgres + Redis via Compose)**

```bash
cp .env.example .env
docker compose up -d postgres redis   # start backing services only
uv run alembic upgrade head           # apply migrations through 0002
uv run python -m scripts.seed         # create demo workspace + print API key
make dev                               # run API on :8000 with hot-reload
```

**Run tests and linting (no live DB required — all mocked)**

```bash
uv sync --group dev
make test    # pytest — 80 tests
make lint    # ruff check
```

**Offline migration check (no DB required)**

```bash
uv run alembic upgrade head --sql
# Prints DDL for all tables and Capstone 2 columns (priority, run_after,
# attempt_count, max_attempts, locked_by, locked_until, last_error)
# and indexes (idx_jobs_ready, ix_jobs_locked_until)
```

> Note: `scheduler` is a placeholder service definition. The `worker` service is implemented and locked (Capstone 2, v0.3-worker-retry); it can be started with `python -m app.workers.main` against a live database.

## Next Steps

**Capstone 2 — Worker Processing and Retry System (locked — v0.3-worker-retry)**

Implemented, independently verified (final lock-gate: Halley PASS, 2026-06-06), 80 tests pass:

- Worker poll loop (`app/workers/main.py`) with graceful SIGTERM/SIGINT shutdown
- `claim_next_job`: `SELECT … FOR UPDATE SKIP LOCKED` filtered by `status=pending` and `run_after`
- `process_job_once`: handler dispatch, success/retry/dead-letter branching, `JobAttempt` recording
- `recover_stuck_jobs`: resets `running` jobs whose lock has expired back to `pending`
- `app/services/retry.py`: `calculate_retry_delay_seconds`, `calculate_next_run_after`, `should_dead_letter`
- Migration `0002` adds `priority`, `run_after`, `attempt_count`, `max_attempts`, `locked_by`, `locked_until`, `last_error` to `jobs`; `worker_id` to `job_attempts`; two claim/recovery indexes

All Capstone 2 passes complete (Core Build, Proof Work, Revision Work, Portfolio Work, Final lock-gate). Capstone 2 locked as v0.3-worker-retry.

**Capstone 3 — Webhook Delivery**

- Webhook endpoint CRUD and signed delivery (HMAC SHA-256)

## Portfolio Highlights (Capstone 2)

- **PostgreSQL row-lock job claiming** — `SELECT … FOR UPDATE SKIP LOCKED` with `priority DESC, created_at ASC` ordering; designed and intended to prevent duplicate processing across concurrent workers without application-level coordination. Live PostgreSQL concurrency proof is deferred to Capstone 6 (all worker tests use mocked async DB sessions).
- **Exponential backoff retry** — pure-Python four-step ladder (30 s / 2 min / 5 min / 15 min) with configurable jitter; logic is I/O-free and fully unit-tested.
- **Dead-letter promotion** — jobs exceeding `max_attempts` are flagged `dead_letter`; recovery path preserved for future replay endpoint.
- **Stuck-job recovery** — a separate pass resets `running` jobs whose lock TTL has expired, guarding against worker crashes and network partitions.
- **80 tests** across retry math, worker state-machine branching, job API, auth, transitions, and health checks.

> **Honest caveats:** Worker tests use `AsyncMock` (no live DB). `FOR UPDATE SKIP LOCKED` concurrency behavior is deferred to Capstone 6. Migration DDL verified offline only.

## Delivery Guarantee (Planned)

ReliableFlow will target retry-safe, idempotent webhook delivery — not true exactly-once delivery.

## Milestones Overview

| Capstone | Scope |
|---|---|
| 0 ✅ | API foundation: FastAPI, health endpoints, Postgres/Redis checks, tooling |
| 1 ✅ | Workspace + API-key auth, job create/list/detail API, idempotency, state machine, 45 tests |
| 2 ✅ | Worker processing, retry/backoff, dead-letter queue — locked (v0.3-worker-retry), 80 tests. Caveats: mocked worker tests, live row-lock proof deferred to Capstone 6 |
| 3 | Webhook endpoint management, signed webhook delivery |
| 4 | Idempotency hardening, scheduler service |
| 5 | Observability, structured logs, metrics summary, debugging docs |
| 6 | Docker Compose finalization, GitHub Actions CI, portfolio polish |
