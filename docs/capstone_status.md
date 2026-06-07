# ReliableFlow — Capstone Status

| Capstone | Scope | Status |
|---|---|---|
| 0 | API foundation: FastAPI, health endpoints (`/health/live`, `/health/ready`), Postgres + Redis connectivity checks, Alembic skeleton, Docker Compose backing services, Makefile, `.env.example`, project tooling | ✅ Complete |
| 1 | Workspace + API-key auth, `jobs` / `job_attempts` tables, job API (create / list / detail), idempotency, centralized job state machine, 45 tests, seed scripts, proof docs | ✅ Complete / locked (v0.2-job-api) |
| 2 | Worker service, PostgreSQL row-lock job claiming, retry/backoff, dead-letter queue, stuck-job recovery, worker/retry unit tests | ✅ Complete / locked (v0.3-worker-retry) |
| 3 | Webhook endpoint CRUD, signed webhook delivery (HMAC SHA-256), delivery attempt history, retryable vs. permanent failure logic, mock receiver HMAC verification, contract tests | ✅ Complete / locked (v0.4-webhook-delivery) — final lock-gate passed (Aristotle PASS, 2026-06-06) |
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

---

## Capstone 3 In-Progress Notes

- Core Build date: 2026-06-06
- Core Build verifier: Tesla PASS (fix iteration 2)
- Proof Work date: 2026-06-06
- Revision Work date: 2026-06-06
- Portfolio Work date: 2026-06-06
- Lock date: 2026-06-06
- Final lock-gate verifier: Aristotle PASS (2026-06-06)
- Status: **LOCKED — v0.4-webhook-delivery**

### Core Build verifier command results (Tesla — fix iteration 2)

| Command | Result |
|---|---|
| `make lint` | PASS |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0003` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL for `webhook_endpoints`, `webhook_deliveries`, `webhook_delivery_attempts` |
| import checks (webhook models / routes / service) | PASS |

### What was implemented

- `app/models/webhook.py` — `WebhookEndpoint`, `WebhookDelivery`, `WebhookDeliveryAttempt` models
- `app/schemas/webhook.py` — Pydantic v2 schemas for all webhook types
- `app/services/webhook_delivery_service.py` — HMAC signing, verification, response classification, `deliver_webhook`
- `app/api/routes/webhook_endpoints.py` — CRUD + test-fire routes
- `app/api/routes/webhook_deliveries.py` — delivery list/detail/attempts routes
- `alembic/versions/0003_capstone3_webhook.py` — migration chained from `0002`
- `tests/test_webhooks.py` — 37 new tests (117 total)
- `mock_receiver/app.py` — updated to verify HMAC signatures
- `app/models/__init__.py`, `app/main.py` — webhook models registered and routers mounted

### Final lock-gate command results

| Command | Result |
|---------|--------|
| `git status --short` | PASS — all Capstone 3 staged files present |
| `git diff --cached --check` | PASS — exit 0, no whitespace errors |
| `git diff --check` | PASS — exit 0, no whitespace errors |
| `make lint` | PASS — `All checks passed!` |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS — lock file consistent |
| `uv run alembic heads` | PASS — single head `0003` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL for all three Capstone 3 tables; migration chained `0002 → 0003` |
| import checks (webhook models / schemas / routes / services / `process_job_once`) | PASS |

### Verifier chain

| Pass | Verifier | Outcome |
|------|----------|---------|
| Scope / Pre-Build | Raman | FAIL |
| Scope / Pre-Build fix | Claude | — |
| Scope / Pre-Build | Ptolemy | PASS |
| Core Build | Godel | FAIL |
| Core Build fix 1 | Claude | — |
| Core Build | Confucius | FAIL |
| Core Build fix 2 | Claude | — |
| Core Build final | Tesla | PASS |
| Proof Work | Banach | FAIL |
| Proof Work fix 1 | Claude | — |
| Proof Work | McClintock | PASS |
| Pre-Revision Summary | Agent `019ea0cf-d936-7930-b00f-aba0ccf99f33` (Halley) | PASS |
| Revision Work | Ohm | Exceeded scope — not a clean PASS |
| Revision Work / Portfolio | Ampere | FAIL — final-state audit; reconciliation fix iteration 1 applied |
| Revision Work / Portfolio | Leibniz | FAIL — wording overclaims; fix iteration 2 applied |
| Revision Work / Portfolio | Pasteur | PASS (fix iteration 2) |
| Final lock-gate documentation | Claude Code (lock pass) | Lock docs written; no source modified |
| Final lock-gate independent verification | Descartes | FAIL — README misattributed final lock-gate to Pasteur; lock-doc fix iteration 1 applied |
| Final lock-gate independent verification | Curie | FAIL — stale wording in lock log and capstone_status; lock-doc fix iteration 3 applied |
| Final lock-gate independent verification | Aristotle | PASS (fix iteration 3) — final independent lock-gate PASS; Capstone 3 locked |

### Known non-blocking caveats

- The suite uses mocked/faked DB sessions and in-process ASGITransport; no live-DB or live-HTTP integration test.
- No async dispatcher poller wired; deliveries are created and stored but not dispatched automatically.
- No replay or dead-letter re-queue endpoint in this capstone.
- Migration DDL verified offline only; no live-DB migration was run.
- `mock_receiver/app.py` HMAC verification is covered in-process via `ASGITransport` (valid and invalid signature cases). No live HTTP receiver proof.
- Exactly-once delivery is not claimed; ReliableFlow targets retry-safe, idempotent delivery.
- `DEFAULT_HANDLERS` does not include `webhook.send`; `create_deliveries_for_job` is called as a `process_job_once` side effect, not through the handler registry.
- Raw webhook secret is a plain 64-char hex string on endpoint creation; masked as `rf_whsec_***` on reads.
- `deliver_webhook` is the canonical dispatch function name.
- `FOR UPDATE SKIP LOCKED` live-DB concurrency proof remains deferred to Capstone 6.
