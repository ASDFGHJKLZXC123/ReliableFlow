# Incomplete

**Capstone 0 foundation is complete. Capstone 1 and all later milestones remain.**

Verified by independent sub-agent audit on 2026-06-06.

---

## What Capstone 0 delivered

### API and health foundation
- FastAPI service (`app/main.py`) with `/health/live` and `/health/ready` endpoints that check PostgreSQL and Redis connectivity.
- `tests/` health endpoint tests (pytest collection passes; no model tests or conftest fixtures).

### Project scaffolding
- `app/` package: `api/`, `core/`, `db/`, `workers/`, `scheduler/` directory scaffolds. `app/db/` contains a Base metadata placeholder only — no SQLAlchemy models.
- `pyproject.toml` with all declared dependencies (FastAPI, SQLAlchemy async, Alembic, Redis, httpx, pytest, Ruff, uv).
- `alembic.ini` and `alembic/` directory skeleton ready for migration scripts (no migration scripts written).
- `docker-compose.yml` defining `postgres` and `redis` backing services (plus placeholder `api`, `worker`, `scheduler`, `mock-receiver` stubs).
- `Dockerfile` and `Makefile` with `dev`, `test`, `lint`, `format`, `migrate`, `seed`, `worker`, `scheduler`, `compose-up`, `compose-down`, `logs` targets. `make lint` runs Ruff only.
- `.env.example` with all required environment variable keys.
- `mock_receiver/app.py` basic stub.
- `scripts/seed.py` and `scripts/create_api_key.py` TODO stubs (not yet functional).

---

## What Capstone 1+ must deliver

- **Database models and migrations** — `workspaces`, `api_keys`, `jobs`, `job_attempts`, `webhook_endpoints`, `webhook_deliveries`, `webhook_delivery_attempts`, `scheduled_jobs`, `audit_events`.
- **API-key authentication and tenant isolation** — hash-only storage, workspace-scoped request context.
- **Job API** — create, list, detail, cancel, retry, attempt history endpoints.
- **Job state machine** — centralized transitions, invalid-transition errors, unit tests.
- **Worker service** — job claiming with PostgreSQL `FOR UPDATE SKIP LOCKED`, retry/backoff, dead-letter handling, stuck-job recovery.
- **Webhook endpoint management** — CRUD, URL validation, endpoint test delivery.
- **Signed webhook delivery** — HMAC SHA-256 signatures, delivery attempt history, retryable vs. permanent failure logic, dead-letter replay.
- **Idempotency keys** — unique index, duplicate-request detection, concurrency tests.
- **Scheduler service** — cron parsing, recurring job creation, idempotency-key deduplication.
- **Observability** — request IDs, structured JSON logs, metrics summary endpoint, audit events, debugging writeups.
- **Tests** — 50+ unit, integration, concurrency, and E2E tests.
- **CI/CD** — GitHub Actions lint + test + Docker build pipeline.
- **mock_receiver HMAC verification** — currently a stub with no signature checking.
- **Seed and create_api_key scripts** — currently print "TODO" and exit.
