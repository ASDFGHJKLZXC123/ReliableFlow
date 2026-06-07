# Capstone 1 Pre-Build Log

**Date:** 2026-06-06  
**Role:** Pre-build / planning record (no code written)  
**Author:** Lead/Integrator

---

## What was done

Reviewed Capstone 0 locked state at commit `37eca38` and defined the full target scope for Capstone 1.

## Files inspected

- `app/main.py`
- `app/core/config.py`
- `app/db/base.py`
- `app/db/session.py`
- `app/api/routes/health.py`
- `alembic/env.py`
- `tests/test_health.py`
- `pyproject.toml`

## Verification commands run

None (pre-build log; no shell commands permitted in this role).

## Starting point — Capstone 0 locked state

The foundation at commit `37eca38` provides:

- FastAPI application with a single `/health/live` and `/health/ready` router.
- `pydantic-settings` config in `app/core/config.py` (database URL, Redis URL, env/host/port).
- Async SQLAlchemy engine + session factory in `app/db/session.py`.
- `DeclarativeBase` stub in `app/db/base.py` — no ORM models defined yet.
- Alembic `env.py` wired to `Base.metadata` and `settings.database_url` — no migration files generated yet.
- Four passing health tests (liveness, readiness-ok, postgres-fail, redis-fail) using `AsyncMock` patches.
- `pyproject.toml` with all runtime and dev dependencies declared.

**Not present:** any database models, Alembic migration files, auth layer, workspace/API-key concepts, job API, or seed data.

---

## Capstone 1 target scope

### Database models (SQLAlchemy ORM, all in `app/models/`)

| Model | Key columns |
|---|---|
| `Workspace` | `id` (UUID PK), `name`, `created_at` |
| `ApiKey` | `id` (UUID PK), `workspace_id` (FK), `key_hash` (SHA-256 hex), `prefix` (first 8 chars for display), `created_at`, `revoked_at` |
| `Job` | `id` (UUID PK), `workspace_id` (FK), `status` (enum), `payload` (JSONB), `idempotency_key` (unique per workspace), `created_at`, `updated_at` |
| `JobAttempt` | `id` (UUID PK), `job_id` (FK), `attempt_number`, `started_at`, `finished_at`, `outcome`, `error_detail` |

### Status enum

`JobStatus`: `pending`, `running`, `succeeded`, `failed`, `cancelled`

### Alembic migrations

One initial migration file auto-generated from the four models above. Applied before tests run via `alembic upgrade head`.

### Authentication

- HTTP header `X-Api-Key: <raw key>` on every protected endpoint.
- FastAPI dependency (`app/api/deps.py`) hashes the incoming key with SHA-256, looks up `ApiKey` by hash, joins `Workspace`, rejects if not found or revoked. Returns resolved `Workspace` ORM object.
- No JWT, no OAuth — API-key only for this capstone.

### Tenant isolation

All database queries in job endpoints filter by `workspace_id` derived from the authenticated API key. No cross-workspace data leakage.

### Job API endpoints (`/jobs`, mounted at `app/api/routes/jobs.py`)

| Method | Path | Description |
|---|---|---|
| `POST` | `/jobs` | Create a job; body: `payload` (any JSON object), optional `idempotency_key` (string ≤ 255 chars). Returns 201 with job object. Duplicate `idempotency_key` within the same workspace returns the existing job (200). |
| `GET` | `/jobs/{job_id}` | Fetch a single job by UUID. 404 if not found or belongs to another workspace. |
| `GET` | `/jobs` | List jobs for the workspace; supports optional `?status=` filter; returns array. |

### Pydantic schemas (`app/schemas/`)

- `JobCreate`: `payload: dict`, `idempotency_key: str | None`
- `JobRead`: `id`, `workspace_id`, `status`, `payload`, `idempotency_key`, `created_at`, `updated_at`
- `ApiKeyRead`: `id`, `prefix`, `workspace_id`, `created_at`

### Seed / demo data (`scripts/seed.py` or Alembic `data` migration)

- One demo `Workspace` named `"demo"`.
- One `ApiKey` for that workspace. Raw key printed to stdout once; only the hash stored. Prefix stored for display.

### Tests

- `tests/test_auth.py`: missing key → 401, invalid key → 401, revoked key → 401, valid key → passes dependency.
- `tests/test_jobs.py`: create job (201), get job (200), list jobs, idempotency (same key same workspace → 200 existing), cross-workspace isolation (404), invalid payload → 422.

All tests use an in-memory SQLite or test-scoped Postgres session with rollback isolation (implementation choice left to implementer, but no live DB required).

---

## Out of scope for Capstone 1

The following must **not** be implemented in this capstone:

- Worker processing loop (picking up `pending` jobs and executing them)
- Retry scheduling and backoff logic
- Webhook delivery (outbound HTTP callbacks)
- Scheduler / cron-triggered jobs
- Idempotency beyond the basic unique-constraint + "return existing" behaviour described above
- Rate limiting
- Admin or management API beyond the seed script

---

## Successful checks

- Capstone 0 code base confirmed intact and readable.
- Scope boundary is unambiguous: auth + job CRUD + migrations only.

## Failed checks

None (pre-build; no execution performed).

## Known risks

- Alembic auto-generate requires models to be imported before `Base.metadata` is inspected; implementer must ensure `app/models/__init__.py` imports all model classes.
- SHA-256 key hashing must be constant-time-safe at lookup; standard `secrets.compare_digest` should be used if comparing raw values, but since we hash before DB lookup this is already safe.
- `idempotency_key` uniqueness constraint must be scoped to `(workspace_id, idempotency_key)`, not globally.
- SQLite does not support `JSONB`; test suite must either use Postgres or map `payload` to `JSON` type with a dialect-aware column definition.

## Final status

**Pre-build complete. Ready for Capstone 1 implementation pass.**

---

## Post-Build Clarification Note (appended 2026-06-06, Revision Work pass)

The status enum entry listed above as `cancelled` (two `l`s) was implemented as `canceled` (one `l`, American English spelling) throughout the codebase. This is consistent across `app/models/job.py` (enum definition), `alembic/versions/0001_capstone1_core.py` (migration), `app/schemas/job.py`, all test files, and this log suite. The pre-build note was written before the implementation choice was made; the drift is documentation-only and not a code defect. No enum names were changed during Revision Work.
