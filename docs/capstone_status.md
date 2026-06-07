# ReliableFlow — Capstone Status

| Capstone | Scope | Status |
|---|---|---|
| 0 | API foundation: FastAPI, health endpoints (`/health/live`, `/health/ready`), Postgres + Redis connectivity checks, Alembic skeleton, Docker Compose backing services, Makefile, `.env.example`, project tooling | ✅ Complete |
| 1 | Workspace + API-key auth, `jobs` / `job_attempts` tables, job API (create / list / detail), idempotency, centralized job state machine, 45 tests, seed scripts, proof docs | ✅ Complete / locked (v0.2-job-api) |
| 2 | Worker service, PostgreSQL row-lock job claiming, retry/backoff, dead-letter queue, stuck-job recovery, worker/retry unit tests | ✅ Complete / locked (v0.3-worker-retry) |
| 3 | Webhook endpoint CRUD, signed webhook delivery (HMAC SHA-256), delivery attempt history, retryable vs. permanent failure logic, mock receiver HMAC verification, contract tests | ⬜ Planned |
| 4 | Idempotency hardening (atomic duplicate check, concurrency tests), scheduler service (cron parsing, recurring job creation) | ⬜ Planned |
| 5 | Request ID middleware, structured JSON logs, metrics summary endpoint, audit events, debugging writeups (`duplicate_webhook_delivery`, `stuck_job_recovery`, `tenant_isolation_bug`) | ⬜ Planned |
| 6 | Dockerfile + Docker Compose finalization (all services), GitHub Actions CI (lint / test / Docker build), README badges, architecture diagram, demo script, portfolio polish | ⬜ Planned |

---

## Capstone 0 Completion Notes

- Audit date: 2026-06-06
- Verified by independent sub-agent review against `BUILDING_PLAN.md` and `README.md`.
- `app/` has foundation package scaffolding: `__init__.py`, `main.py`, health endpoints. Model files, service modules, and Alembic migration version files were not implemented at Capstone 0.
- `worker` and `scheduler` Compose service definitions are placeholders; they start and exit immediately.
- `mock_receiver/app.py` and original `scripts/seed.py` / `scripts/create_api_key.py` were non-functional stubs at Capstone 0.

---

## Capstone 1 Lock Notes

- Core Build date: 2026-06-06
- Proof Work date: 2026-06-06
- Revision Work date: 2026-06-06
- Portfolio Work date: 2026-06-06
- Lock date: 2026-06-06
- Status: **LOCKED — v0.2-job-api**

### Final lock-gate command results (Kant)

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `make test` | PASS — 45 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — `0001` is head |
| `uv run alembic upgrade head --sql` | PASS — DDL printed for all four tables |
| import check (`job_status`, `transitions`) | PASS |

### Verifier chain

| Verifier | Role | Outcome |
|----------|------|---------|
| Tesla | Core Build final | PASS |
| Dirac | Proof Work | PASS |
| Hume | Revision Work | PASS |
| Russell | Portfolio Work | PASS |
| Kant | Final lock-gate | PASS |

### Known caveats (non-blocking)

- No live-DB integration test. All 45 tests mock the database session. Migration DDL verified offline via `alembic upgrade head --sql` only. Constraint behavior (partial unique index, PostgreSQL enum type) unconfirmed against a live database. Planned for Capstone 2.
- Idempotency duplicate check is not atomic under concurrent requests. Race-condition hardening deferred to Capstone 4.
- `app/services/job_status.py` compatibility re-export has no callers at Capstone 1 scope; safe to remove in a later capstone.

### Auth
- `workspaces` and `api_keys` ORM models; Alembic migration `0001_capstone1_core.py`.
- SHA-256 key hashing; raw key shown once on creation, never stored.
- `X-Api-Key` header auth; missing/invalid/revoked keys return 401.

### Job API
- `jobs` table with `job_type`, `payload`, `idempotency_key`, `status` enum, `workspace_id` FK.
- `job_attempts` table created in migration; worker population deferred to Capstone 2.
- `POST /api/v1/jobs` (201 create; 200 on idempotency match), `GET /api/v1/jobs` (with `?status=` filter), `GET /api/v1/jobs/{job_id}` (404 on miss).
- Pydantic v2 schemas with payload non-empty and `idempotency_key ≤ 255 chars` validation.

### Idempotency
- Application-layer check + partial unique index on `(workspace_id, idempotency_key)`.
- Not atomic under concurrent duplicate requests; hardening is Capstone 4.

### Transition policy
- `app/services/transitions.py`: `VALID_TRANSITIONS` + `is_valid_transition` (canonical source).
- `app/services/job_status.py`: compatibility re-export only, no duplicate logic.
- 16 parametrized transition tests cover valid and invalid transitions.

### Tests
- 45 total: 8 auth + 17 jobs + 16 transitions + 4 health.
- All tests mock the database session. No live-DB integration test at Capstone 1.
- Live-DB verification (migration DDL, unique index, enum type) deferred to Capstone 2.

### Scripts
- `scripts/seed.py` — idempotent; creates `demo` workspace, prints raw key once.
- `scripts/create_api_key.py` — creates additional API keys for an existing workspace.

### Known remaining concern
- No live-DB integration test. Migration DDL was verified offline via `alembic upgrade head --sql`. Constraint behavior (partial unique index, PostgreSQL enum type) is not confirmed against a live database until Capstone 2.

---

## Capstone 2 In-Progress Notes

- Core Build date: 2026-06-06
- Proof Work date: 2026-06-06
- Revision Work date: 2026-06-06
- Portfolio Work date: 2026-06-06
- Lock date: 2026-06-06
- Status: **LOCKED — v0.3-worker-retry**

### Final lock-gate command results (Halley)

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0002` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL printed for all Capstone 2 columns and indexes |
| import checks (retry / worker / transitions / job_status / workers.main) | PASS |

### Core Build verifier command results (Dewey)

| Command | Result |
|---|---|
| `make lint` | PASS |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0002` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL with new columns and indexes |
| import checks (retry / worker / transitions / job_status / workers.main) | PASS |

### What was implemented

- `app/services/retry.py` — pure retry/backoff functions
- `app/services/worker.py` — `claim_next_job`, `process_job_once`, `recover_stuck_jobs`, `WorkerConfig`
- `app/workers/main.py` — async poll loop with SIGTERM/SIGINT graceful shutdown
- `app/services/transitions.py` — added `running→pending`, `failed→pending`, `apply_transition`
- `app/services/job_status.py` — re-exported new symbols
- `app/models/job.py` — 7 new columns + `idx_jobs_ready` index
- `alembic/versions/0002_capstone2_worker_retry.py` — migration chained from `0001`
- `tests/test_retry.py` (14 tests), `tests/test_worker.py` (20 tests)

### Known non-blocking caveats

- No live-DB row-lock proof; `AsyncMock` sessions only. Deferred to Capstone 6.
- **Offline migration SQL only.** Migration DDL verified via `alembic upgrade head --sql`; no live-DB migration was run. Constraint and index behavior against a running PostgreSQL instance is not confirmed until a live-DB test environment exists.
- Recovery (`recover_stuck_jobs`) does not charge an attempt against `attempt_count`. Intentional per scope spec.
- Default job handlers (`email.mock_send`, `report.generate`) are no-ops; real dispatch is future work.

### Final lock-gate

Final lock-gate complete — Halley PASS. Capstone 2 locked as v0.3-worker-retry on 2026-06-06.
