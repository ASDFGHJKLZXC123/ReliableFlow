# Incomplete

**Capstone 0 and Capstone 1 are locked. All later milestones remain.**

---

## What Capstone 0 delivered

- FastAPI service with `/health/live` and `/health/ready` endpoints (PostgreSQL + Redis checks).
- Project scaffolding: `app/`, `alembic/`, `docker-compose.yml`, `Dockerfile`, `Makefile`, `pyproject.toml`, `.env.example`.
- `scripts/seed.py` and `scripts/create_api_key.py` stubs (non-functional at Capstone 0).

---

## What Capstone 1 delivered (locked — v0.2-job-api)

### Auth and workspace layer
- `workspaces` and `api_keys` ORM models and Alembic migration (`0001_capstone1_core.py`).
- SHA-256 API-key hashing; raw key shown once, only hash stored.
- `X-Api-Key` header auth dependency (`app/api/deps.py`, `app/core/security.py`); missing/invalid/revoked keys return 401.

### Job API
- `jobs` table: `job_type`, `payload`, `idempotency_key`, `status` (enum: `pending`, `running`, `succeeded`, `failed`, `dead_letter`, `canceled`), `workspace_id` FK.
- `job_attempts` table: created in migration, ready for Capstone 2 worker population.
- `POST /api/v1/jobs` — creates job (201); returns existing job (200) on duplicate `idempotency_key`.
- `GET /api/v1/jobs` — lists jobs for authenticated workspace; supports `?status=` filter.
- `GET /api/v1/jobs/{job_id}` — fetch single job; 404 on miss.
- Pydantic v2 schemas (`JobCreate`, `JobRead`, `JobListRead`) with payload non-empty and `idempotency_key` length validation.

### Idempotency
- Application-layer duplicate check on `(workspace_id, idempotency_key)`.
- Partial unique index on that pair in the migration.
- Note: not atomic under concurrent duplicate requests; race-condition hardening is Capstone 4.

### Transition policy
- `app/services/transitions.py`: `VALID_TRANSITIONS` dict + `is_valid_transition` function; canonical source.
- `app/services/job_status.py`: thin compatibility re-export; no logic duplication.
- Route layer does not call the transition service at Capstone 1 scope (worker will use it in Capstone 2).

### Tests
- 45 tests: 8 auth, 17 jobs, 16 transitions, 4 health. All mocked; no live-DB test.
- `make test` passes; `make lint` passes; `uv lock --check` passes.

### Scripts and docs
- `scripts/seed.py` — idempotent; creates `demo` workspace and prints raw API key once.
- `scripts/create_api_key.py` — creates additional keys for an existing workspace.
- `docs/api_examples.md` — full curl examples for auth, job create/list/detail API, idempotency, validation errors, and proof commands.

### Known non-blocking concerns carried forward
- No live-DB integration test; migration DDL verified via `alembic upgrade head --sql` only. Live-DB test planned for Capstone 2.
- `job_status.py` compatibility wrapper has no callers at Capstone 1 scope; safe to delete in a later capstone.
- `canceled` (one `l`) is the canonical spelling throughout all source and tests.

---

## What remains

### Capstone 2+
- **Worker service** — job claiming (`FOR UPDATE SKIP LOCKED`), `running → succeeded / failed` transitions, `job_attempts` population.
- **Retry/backoff and dead-letter** — `failed → pending` retry, `failed → dead_letter` after max attempts, stuck-job recovery.
- **Webhook endpoint management** — CRUD, URL validation.
- **Signed webhook delivery** — HMAC SHA-256, delivery attempt history, retryable vs. permanent failure logic, dead-letter replay.
- **Idempotency hardening** — atomic duplicate check, concurrency tests.
- **Scheduler service** — cron parsing, recurring job creation.
- **Observability** — request IDs, structured JSON logs, metrics summary endpoint, audit events, debugging writeups.
- **CI/CD** — GitHub Actions lint + test + Docker build.
- **`mock_receiver`** — HMAC signature verification (currently a stub).
- **Tests** — concurrency, E2E, live-DB integration tests (50+ total planned).
