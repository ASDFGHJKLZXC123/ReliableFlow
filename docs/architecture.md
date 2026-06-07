# ReliableFlow Architecture

## Components

| Component | Path | Role |
|---|---|---|
| API | `app/main.py` | FastAPI entrypoint; mounts all routers |
| Config | `app/core/config.py` | Pydantic-settings; reads `.env` |
| DB base | `app/db/base.py` | SQLAlchemy `DeclarativeBase` |
| DB session | `app/db/session.py` | Async engine + session factory |
| Health routes | `app/api/routes/health.py` | `/health/live` and `/health/ready` |
| Auth dependency | `app/api/deps.py` | `require_workspace` — reads `X-Api-Key`, validates SHA-256 hash |
| Security | `app/core/security.py` | `hash_api_key` and `verify_api_key` helpers |
| Job routes | `app/api/routes/jobs.py` | `POST /api/v1/jobs`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{job_id}` |
| Transition service | `app/services/transitions.py` | `VALID_TRANSITIONS` dict + `is_valid_transition`; canonical state machine |
| Job status compat | `app/services/job_status.py` | Re-exports from `transitions.py`; no logic duplication |
| Migrations | `alembic/` | Async Alembic env wired to `Base.metadata` |
| Seed script | `scripts/seed.py` | Creates `demo` workspace + prints raw API key once |
| Key script | `scripts/create_api_key.py` | Creates additional keys for an existing workspace |
| Worker entrypoint | `app/workers/main.py` | Async poll loop; `run_worker()` with SIGTERM/SIGINT shutdown |
| Worker service | `app/services/worker.py` | `claim_next_job`, `process_job_once`, `recover_stuck_jobs`, `WorkerConfig` |
| Retry service | `app/services/retry.py` | `calculate_retry_delay_seconds`, `calculate_next_run_after`, `should_dead_letter` |
| Scheduler | `app/scheduler/main.py` | Placeholder — recurring job creation (future capstone) |

## Database Models (Capstone 1 + Capstone 2)

| Model | Table | Notes |
|---|---|---|
| `Workspace` | `workspaces` | Tenant root; `slug`, `name` |
| `ApiKey` | `api_keys` | `key_hash` (SHA-256), `workspace_id` FK, `revoked` flag |
| `Job` | `jobs` | `job_type`, `payload`, `status` enum, `idempotency_key`, `workspace_id` FK; Capstone 2 adds: `priority`, `run_after`, `attempt_count`, `max_attempts`, `locked_by`, `locked_until`, `last_error`; `idx_jobs_ready` index |
| `JobAttempt` | `job_attempts` | `job_id` FK, attempt metadata; `worker_id` added in Capstone 2; populated by `process_job_once` |

## Job Status Enum

```
pending → running → succeeded
                 → failed → pending (retry, Capstone 2)
                          → dead_letter (max attempts, Capstone 2)
pending → canceled
running → canceled
```

Canonical transitions are defined in `app/services/transitions.py`.

## API Endpoints (Capstone 1)

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health/live` | None | Liveness probe |
| GET | `/health/ready` | None | Readiness probe (Postgres + Redis) |
| POST | `/api/v1/jobs` | `X-Api-Key` | Create job; 201 new, 200 on idempotency match |
| GET | `/api/v1/jobs` | `X-Api-Key` | List jobs for workspace; `?status=` filter |
| GET | `/api/v1/jobs/{job_id}` | `X-Api-Key` | Fetch single job; 404 on miss |

## Authentication Flow

1. Client sends `X-Api-Key: rfk_<64 hex chars>` header.
2. `require_workspace` dependency hashes the key with SHA-256 and queries `api_keys`.
3. Missing key, hash mismatch, or revoked key → 401.
4. Valid key → workspace object injected into route handler.

## Data Stores

- **PostgreSQL 16** — primary relational store (async via `asyncpg`).
- **Redis 7** — queue backend and cache (async via `redis-py`). Used in health check; job queue signaling (e.g., Redis-based wake-up) is not yet implemented and deferred to a future capstone.

## Worker Processing (Capstone 2)

`app/services/worker.py` implements three async functions:

- **`claim_next_job(db, config, now)`** — `SELECT … FOR UPDATE SKIP LOCKED LIMIT 1` on `status=pending AND run_after<=now`, ordered by `priority DESC, created_at ASC`. Sets `status=running`, increments `attempt_count`, sets `locked_by`/`locked_until`.
- **`process_job_once(db, config, handlers, now_fn)`** — one full poll cycle: claim → create `JobAttempt` → dispatch → success/retry/dead-letter branch → clear lock → commit.
- **`recover_stuck_jobs(db, now, limit)`** — resets `status=running AND locked_until < now` rows back to `pending`.

`app/services/retry.py` provides pure retry math with no I/O:

- `RETRY_DELAYS_SECONDS = (30, 120, 300, 900)` — four-step backoff ladder.
- `calculate_retry_delay_seconds(attempt_number, jitter_seconds=0)`
- `calculate_next_run_after(attempt_number, now, jitter_seconds=0)`
- `should_dead_letter(attempt_count, max_attempts=5)`

## Future Boundaries

The following are out of scope for Capstone 2 and will be added in later capstones:

- Webhook endpoint CRUD and signed delivery (Capstone 3)
- Idempotency race hardening and scheduler service (Capstone 4+)
- Structured logs, metrics endpoint, audit events, CI/CD (Capstone 5–6)
- Live-DB concurrency tests for `FOR UPDATE SKIP LOCKED` (Capstone 6)
