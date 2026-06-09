# ReliableFlow — Background Jobs & Webhook Delivery Platform

ReliableFlow is a planned backend platform for submitting background jobs, processing them asynchronously, delivering signed webhooks, retrying failures safely, inspecting delivery attempts, replaying dead-letter jobs, and monitoring queue health.

**Current state -- Capstone 7 LOCKED as v1.0-portfolio-release (2026-06-07); final independent lock-gate PASS (Helmholtz); 204 tests; 91% coverage; git tag: v1.0-portfolio-release.** Capstones 0–7 are locked. Capstone 7 adds a React admin dashboard (`frontend/admin/`) with queue overview, jobs, job detail, webhook endpoints, deliveries, dead-letter, and schedules pages with mock fixtures and API-key entry UX. Capstone 6 adds: request-id middleware (`app/core/request_context.py`, injected via `app/main.py`), structured JSON logging (`app/core/logging.py`), `GET /api/v1/metrics/summary` workspace-scoped endpoint, debugging writeups (`docs/debugging/`), Dockerfile finalization (single-stage, python:3.13-slim), Docker Compose finalization (worker and scheduler services, env-configurable ports), GitHub Actions CI (three jobs: `test` -- lint, format-check, run migrations, test with coverage, upload coverage; `migration-check` -- alembic heads + dry-run SQL; `docker-build` -- Docker image build), and observability proof tests (`tests/test_metrics.py`, `tests/test_request_id.py`). Core Build: 193 tests. Full Proof Work suite: 204 tests, 91% coverage. Verifier chain: Core Build -- Noether PASS; Proof Work -- Hilbert PASS; Pre-Revision Summary written; Revision Work -- Nietzsche FAIL, fix iteration 1, Euclid re-verification PASS; Portfolio Work -- Bohr FAIL (request-ID UUID overclaim), fix iteration 1, Darwin FAIL (Compose image tag mismatch), fix iteration 2, Volta PASS; lock-gate -- Fermat FAIL (metrics "delivered" key), fix iteration 1; Plato FAIL (test fixture "delivered" key), fix iteration 2; Helmholtz PASS (final independent lock-gate re-verification). Capstone 7 LOCKED as v1.0-portfolio-release (2026-06-07); git tag: v1.0-portfolio-release. **Historical context -- Capstone 6 LOCKED as v0.7-production-ready-backend (2026-06-07):** request-id middleware, structured logs, metrics summary, observability proof; 204 tests at lock. **Historical context -- Capstone 5 LOCKED as v0.6-scheduler-replay (Franklin PASS, 2026-06-07):** `scheduled_jobs` table and `ScheduledJob` model, schedule CRUD API, scheduler poll loop, duplicate-run prevention via idempotency key, dead-letter job replay and webhook replay, `audit_events` table; 171 tests at lock. **Historical context -- Capstone 4 LOCKED as v0.5-saas-hardening (Mill PASS, 2026-06-07):** idempotency race hardening, cross-workspace tenant isolation tests, API-key auth docs; 130 tests at that lock. **Historical context -- Capstone 3 locked as v0.4-webhook-delivery (Aristotle PASS, 2026-06-06):** webhook endpoint CRUD, HMAC SHA-256 signed delivery, delivery/attempt inspection routes, mock receiver HMAC verification; 117 tests at that lock. **Ongoing caveats:** test suite uses mocked/faked DB sessions and in-process ASGITransport; no live-DB or live-HTTP integration proof; `FOR UPDATE SKIP LOCKED` live concurrency proof not yet demonstrated against live PostgreSQL; migration DDL verified offline only; no async webhook dispatcher poller wired (deliveries stored but not auto-dispatched); no exactly-once guarantee; actor_id=None for replay audit events; Dockerfile is single-stage with root user (multi-stage/non-root not implemented).

The full build plan is in [BUILDING_PLAN.md](BUILDING_PLAN.md). Capstone progress is tracked in [docs/capstone_status.md](docs/capstone_status.md).

## Portfolio Artifacts (Capstone 7)

- **Architecture diagram** -- [docs/architecture.md](docs/architecture.md) -- full system diagram across Capstones 6–7 (Mermaid), component table, API endpoints, state machine, CI pipeline, Docker Compose service map, and known limitations.
- **Demo script** -- [scripts/capstone6_demo_flow.sh](scripts/capstone6_demo_flow.sh) -- curl-based walkthrough covering health checks, X-Request-ID echo, metrics summary, job creation, and offline CI/Compose proof commands. Reads `RF_API_KEY` from env; no secrets committed.
- **Resume bullets** -- [docs/portfolio_resume_bullets.md](docs/portfolio_resume_bullets.md) -- concise truthful bullets covering all capstones and an honest known-limitations table for portfolio reviewers.

## Planned Stack

| Area | Tool |
|---|---|
| API framework | FastAPI, Python 3.13, Pydantic v2 |
| Database | PostgreSQL with SQLAlchemy async and Alembic |
| Cache / queue signal | Redis |
| Workers | Python worker and scheduler services |
| Testing | pytest, pytest-asyncio, concurrency and E2E tests |
| DevOps | Docker Compose, GitHub Actions |

## Running Local Checks (Capstone 7 Proof/Portfolio Work)

**Option A — local dev with live DB (Postgres + Redis via Compose)**

```bash
cp .env.example .env
docker compose up -d postgres redis   # start backing services only
uv run alembic upgrade head           # apply migrations through 0004
uv run python -m scripts.seed         # create demo workspace + print API key
make dev                               # run API on :8000 with hot-reload
```

**Run tests and linting (no live DB required — mocked/faked DB sessions and in-process ASGITransport)**

```bash
uv sync --group dev
make test    # pytest -- 204 tests (Capstone 6 Proof Work)
make lint    # ruff check
```

**Offline migration check (no DB required)**

```bash
uv run alembic upgrade head --sql
# Prints DDL for all tables through 0004: Capstone 2 columns (priority, run_after,
# attempt_count, max_attempts, locked_by, locked_until, last_error), indexes
# (idx_jobs_ready, ix_jobs_locked_until), Capstone 3 tables
# (webhook_endpoints, webhook_deliveries, webhook_delivery_attempts),
# and Capstone 5 tables (scheduled_jobs, audit_events)
```

> Note: The `scheduler` service (`app/scheduler/main.py`) is implemented as of Capstone 5. The `worker` service is implemented and locked (Capstone 2, v0.3-worker-retry); it can be started with `python -m app.workers.main` against a live database.

## Capstone 7 -- Admin Dashboard (Locked: v1.0-portfolio-release)

Capstone 7 Portfolio Work is complete as of 2026-06-07. The `frontend/admin/` SPA is scaffolded,
all seven pages render, and Playwright smoke tests now cover the acceptance criteria in
headless Chromium.

- **Deliverable target:** v1.0-portfolio-release
- **Stack:** React 18 + TypeScript + Vite, Tailwind CSS v3, TanStack Query v5, lucide-react
- **Root directory:** `frontend/admin/`
- **Pages:** Queue Overview (`/`), Jobs (`/jobs`), Job Detail (`/jobs/:id`), Webhook Endpoints
  (`/webhook-endpoints`), Deliveries (`/deliveries`), Dead Letter (`/dead-letter`), Schedules
  (`/schedules`)
- **Mock mode:** if no API key is set in localStorage, all pages render from static fixtures that
  match the real backend response shapes; a banner makes the mock state obvious
- **API key entry:** runtime input stored in localStorage, sent as `X-Api-Key`; clear button
  reverts to demo mode
- **Portfolio validation:** `npm run typecheck`, `npm run build`, `npm run test` (headless Chromium via Playwright),
  and screenshot capture for each dashboard route in `docs/screenshots/`
- Start log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-start.md`
- Core Build log: `docs/implementation-logs/capstone-7/2026-06-07-claude-code-core-build.md`
- Proof Work log: `docs/implementation-logs/capstone-7/2026-06-07-claude-code-proof-work.md`
- Pre-Revision Summary log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-pre-revision-summary.md`
- Revision Work log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-revision-work.md`

**Capstone 7 is LOCKED as v1.0-portfolio-release (2026-06-07); git tag: v1.0-portfolio-release.**

### Capstone 7 startup

```bash
cd frontend/admin
npm install
npm run typecheck
npm run build

# Option A: start app + run Playwright with sandbox-safe bypass
npm run dev -- --host 127.0.0.1 --port 4173 >/tmp/rf-c7-admin.log 2>&1 &
PW_NO_WEBSERVER=1 npm run test
pkill -f "vite -- --host 127.0.0.1 --port 4173" || true

# Option B: if server already running on 4173 (same host)
PW_NO_WEBSERVER=1 npm run test
```

### Capstone 7 revision screenshots

- [Queue Overview mock mode](docs/screenshots/capstone-7-home-mock-mode.png)
- [Jobs list mock mode](docs/screenshots/capstone-7-jobs-mock-mode.png)
- [Job detail mock mode](docs/screenshots/capstone-7-job-detail-mock-mode.png)
- [Dead-letter replay request (mock API)](docs/screenshots/capstone-7-dead-letter-replay-mock-api.png)
- [Webhook endpoints mock mode](docs/screenshots/capstone-7-webhook-endpoints-mock-mode.png)
- [Deliveries mock mode](docs/screenshots/capstone-7-deliveries-mock-mode.png)
- [Schedules mock mode](docs/screenshots/capstone-7-schedules-mock-mode.png)

Optional demo GIF: not added in this pass (route screenshots are included instead).

---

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

**Capstone 3 — Webhook Delivery (locked — v0.4-webhook-delivery)**

Core Build verified (Tesla PASS, fix iteration 2), Proof Work complete (McClintock PASS), Revision/Portfolio reconciliation complete (Pasteur PASS). 117 tests pass. Locked as v0.4-webhook-delivery on 2026-06-06; final independent lock-gate passed (Aristotle PASS, 2026-06-06).

- `WebhookEndpoint`, `WebhookDelivery`, `WebhookDeliveryAttempt` models and migration `0003`
- Webhook endpoint CRUD: `POST/GET/PATCH/DELETE /api/v1/webhook-endpoints`
- Test-fire route: `POST /api/v1/webhook-endpoints/{id}/test` — sends a live signed request
- Delivery inspection: `GET /api/v1/webhook-deliveries`, `GET /api/v1/webhook-deliveries/{id}`, `GET /api/v1/webhook-deliveries/{id}/attempts`
- HMAC SHA-256 signing (`X-ReliableFlow-Signature: sha256=...`) with timestamp-prefixed payload
- `mock_receiver/app.py` updated to verify HMAC signatures
- 37 new tests (117 total); mocked/faked DB sessions and in-process ASGITransport — no live-DB or live-HTTP integration test

Caveats: no async dispatcher poller wired; deliveries stored but not dispatched automatically; no replay/dead-letter re-queue endpoint; migration DDL verified offline only.

## Portfolio Highlights (Capstone 6)

- **Request-ID middleware** -- every request without a client-supplied `X-Request-ID` receives a server-generated ID of the form `req_<random hex>` (via `secrets.token_hex` in `app/core/request_context.py`); client-supplied values are accepted and echoed back unchanged, enabling end-to-end trace correlation in logs.
- **Structured JSON logging** -- `app/core/logging.py` replaces plain `logging.basicConfig` with a JSON formatter; worker, scheduler, and webhook delivery paths emit structured fields (`job_id`, `delivery_id`) for log aggregator queries.
- **Metrics endpoint** -- `GET /api/v1/metrics/summary` returns workspace-scoped counts (jobs by status, webhook deliveries by status) for lightweight operational monitoring without a separate metrics store.
- **Debugging writeups** -- three root-cause analysis docs in `docs/debugging/`: duplicate-webhook-delivery, stuck-running-job, tenant-isolation-bug; describe symptoms, root cause, and resolution in the ReliableFlow context.
- **GitHub Actions CI** -- three-job workflow: `test` (lint with ruff, format-check with ruff, run Alembic migrations against a live service container, pytest with coverage, upload coverage artifact), `migration-check` (alembic heads + offline upgrade SQL), `docker-build` (Docker image build). CI spins up Postgres and Redis service containers for the test job.
- **204 tests (Proof Work)** -- 11 additional tests added in Capstone 6 Proof Work beyond the Core Build baseline (171 at Capstone 5 lock -> 193 at Core Build -> 204 at Proof Work; net gain from broader tenant isolation, E2E flow, SKIP LOCKED compile proof, expired-lock field reset).

> **Honest caveats:** No live-DB concurrency proof; `FOR UPDATE SKIP LOCKED` behavior is verified via compiled SQL inspection only, not against a live PostgreSQL instance. No async webhook dispatcher poller wired; replayed deliveries return to `pending` but are not auto-dispatched. All tests use mocked DB sessions and in-process ASGITransport; no live-DB or live-HTTP integration proof. Dockerfile is single-stage with root user (multi-stage build and non-root user not implemented). Migration DDL verified offline only. `actor_id=None` for replay audit events; key UUID extraction deferred.

## Portfolio Highlights (Capstone 5)

- **Schedule CRUD + `scheduled_jobs` model** -- `POST/GET/PATCH/DELETE /api/v1/schedules` with cron-expression validation, per-workspace tenant isolation, `ScheduledJob` ORM model, and Alembic migration `0004`. Schedules can be enabled/disabled and renamed without deletion; `next_run_at` is computed from the cron expression on creation.
- **Scheduler poll loop with duplicate-run prevention** -- `app/scheduler/main.py` polls active schedules, computes the due-time window, and creates a `Job` row using the idempotency key `schedule_id:scheduled_run_time` (ISO-8601). The partial unique index on `(workspace_id, idempotency_key)` plus an application-layer pre-check prevent duplicate job creation on scheduler restart or race. An `IntegrityError` catch provides a second guard; on race, the schedule is retried on the next tick.
- **Dead-letter job replay** -- `GET /api/v1/dead-letter/jobs` lists all `dead_letter`-status jobs for the workspace; `POST /api/v1/dead-letter/jobs/{job_id}/replay` transitions the job back to `pending`, resets `attempt_count` to 0, and writes an `audit_events` row (`event_type=dead_letter_job_replayed`). Returns 409 if the job is not in `dead_letter` status.
- **Dead-letter webhook replay** -- `GET /api/v1/dead-letter/webhooks` lists dead-letter `WebhookDelivery` rows; `POST /api/v1/dead-letter/webhooks/{delivery_id}/replay` resets the delivery to `pending` with `attempt_count=0` and writes an audit event (`event_type=dead_letter_webhook_replayed`). Replay budget is fully restored; the delivery must be re-dispatched manually (no async poller in Capstone 5).
- **`audit_events` table** -- records `scheduled_job_created` (actor_type=system), `dead_letter_job_replayed`, and `dead_letter_webhook_replayed` (actor_type=api_key) actions with `entity_type`, `entity_id`, `workspace_id`, and optional `metadata_json`.
- **171 tests / 39 targeted Capstone 5 tests** -- 13 schedule CRUD, 14 dead-letter route, 12 scheduler service tests; all mocked; full suite at 171 passing.

> **Honest caveats:** All tests use mocked/faked DB sessions and in-process ASGITransport; no live-DB or live-HTTP integration proof. Migration DDL verified offline only (`uv run alembic upgrade head --sql`). No async webhook dispatcher poller wired; replayed deliveries return to `pending` but are not auto-dispatched. `actor_id=None` for replay audit events (`require_workspace` yields `Workspace`, not `APIKey`; key UUID extraction deferred to Capstone 6). Scheduler `IntegrityError` race path does not advance `next_run_at` on conflict (rollback reverts the update); the schedule is retried on the next tick -- no exactly-once guarantee.

## Portfolio Highlights (Capstone 4)

- **Idempotency race hardening** -- `POST /api/v1/jobs` wraps the commit in an `IntegrityError` catch against the existing partial unique index `(workspace_id, idempotency_key)`; on conflict: rollback, tenant-scoped re-fetch, return 200. Concurrent duplicate requests never return 500. No `INSERT ... ON CONFLICT` implementation; recovery is handled at the application layer only.
- **Tenant isolation audit** -- `tests/test_tenant_isolation.py` (11 tests) asserts that all job and webhook routes filter by `workspace_id` in WHERE clauses and that cross-workspace access returns 404 or empty results.
- **API-key auth documentation** -- `docs/api_key_auth.md` documents the `X-Api-Key` header contract, SHA-256 hashed storage, `api_keys.is_revoked` flag behavior, 401 cases, and the rationale for not adding a `Bearer` alias in this capstone.
- **13 new tests; 130 total** -- 2 idempotency race tests + 11 tenant isolation tests added to the 117-test Capstone 3 baseline.

> **Honest caveats:** IntegrityError recovery is tested via mocked DB sessions only; no live-DB concurrency proof. Tenant isolation tests verify query shape and route behavior via mocked sessions; no live two-workspace proof. No `ON CONFLICT` clause implemented. No Bearer alias added. api_keys.is_revoked and X-Api-Key are documented; no SQLSTATE/UniqueViolation subtype inspection; IntegrityError recovery gated by idempotency_key presence. Capstone 4 LOCKED as v0.5-saas-hardening (Mill PASS, 2026-06-07).

## Portfolio Highlights (Capstone 3)

- **Signed webhook delivery** — HMAC SHA-256 signing with a timestamp-prefixed payload and `X-ReliableFlow-Signature: sha256=...` header; signatures are verified in the mock receiver and in unit tests. Raw endpoint secrets are 64-char hex; read responses mask them as `rf_whsec_***`.
- **Delivery + attempt inspection** — `GET /api/v1/webhook-deliveries`, `/webhook-deliveries/{id}`, and `/webhook-deliveries/{id}/attempts` give consumers full observability into delivery state and per-attempt HTTP status/response body.
- **Webhook endpoint CRUD** — `POST/GET/PATCH/DELETE /api/v1/webhook-endpoints` with per-workspace isolation; endpoints can be enabled/disabled without deletion.
- **Test-fire route** — `POST /api/v1/webhook-endpoints/{id}/test` sends a live signed request to the configured URL, returning the raw HTTP status and body; mock receiver HMAC verification is covered in-process via `ASGITransport` (no live HTTP proof).
- **37 new tests (117 total)** covering endpoint CRUD, HMAC signing, response classification, delivery inspection, and mock-receiver signature verification; all passing. The suite uses mocked/faked DB sessions and in-process ASGITransport; no live DB or live HTTP proof.
- **Canonical service contract** — `deliver_webhook` in `app/services/webhook_delivery_service.py` is the single dispatch entry-point; `create_deliveries_for_job` is a job-success side effect, not a background loop.

> **Honest caveats:** The suite uses mocked/faked DB sessions and in-process ASGITransport; no live DB or live HTTP proof. No async dispatcher poller wired; deliveries are created and stored but not dispatched automatically. No replay/dead-letter re-queue endpoint. Migration DDL verified offline only. No exactly-once delivery guarantee. `worker DEFAULT_HANDLERS` does not include `webhook.send`.

## Portfolio Highlights (Capstone 2)

- **PostgreSQL row-lock job claiming** — `SELECT … FOR UPDATE SKIP LOCKED` with `priority DESC, created_at ASC` ordering; designed and intended to prevent duplicate processing across concurrent workers without application-level coordination. Live PostgreSQL concurrency proof is deferred to Capstone 6 (all worker tests use mocked async DB sessions).
- **Exponential backoff retry** — pure-Python four-step ladder (30 s / 2 min / 5 min / 15 min) with configurable jitter; logic is I/O-free and fully unit-tested.
- **Dead-letter promotion** — jobs exceeding `max_attempts` are flagged `dead_letter`; recovery path preserved for future replay endpoint.
- **Stuck-job recovery** — a separate pass resets `running` jobs whose lock TTL has expired, guarding against worker crashes and network partitions.
- **80 tests** across retry math, worker state-machine branching, job API, auth, transitions, and health checks (Capstone 2 lock). 117 total tests including Capstone 3 webhook suite.

> **Honest caveats:** Worker tests use `AsyncMock` (no live DB). `FOR UPDATE SKIP LOCKED` concurrency behavior is deferred to Capstone 6. Migration DDL verified offline only.

## Delivery Guarantee (Planned)

ReliableFlow will target retry-safe, idempotent webhook delivery — not true exactly-once delivery.

## Milestones Overview

| Capstone | Scope |
|---|---|
| 0 ✅ | API foundation: FastAPI, health endpoints, Postgres/Redis checks, tooling |
| 1 ✅ | Workspace + API-key auth, job create/list/detail API, idempotency, state machine, 45 tests |
| 2 ✅ | Worker processing, retry/backoff, dead-letter queue — locked (v0.3-worker-retry), 80 tests. Caveats: mocked worker tests, live row-lock proof deferred to Capstone 6 |
| 3 ✅ | Webhook endpoint CRUD, HMAC signed delivery, delivery/attempt inspection — locked (v0.4-webhook-delivery), 117 tests; final lock-gate passed (Aristotle PASS, 2026-06-06). Caveats: mocked/faked DB sessions and in-process ASGITransport; no live-DB/HTTP proof; no dispatcher poller; no exactly-once guarantee |
| 4 ✅ | Idempotency race hardening (IntegrityError recovery against existing partial unique index), cross-workspace tenant isolation tests, API-key auth docs -- LOCKED (v0.5-saas-hardening, 2026-06-07); final independent lock-gate passed (Mill PASS, 2026-06-07) |
| 5 ✅ | Scheduler + dead-letter replay: scheduled_jobs table/model, schedule CRUD API, scheduler poll loop, duplicate prevention for scheduled runs, dead-letter job replay (GET /api/v1/dead-letter/jobs, POST /api/v1/dead-letter/jobs/{job_id}/replay), dead-letter webhook replay (GET /api/v1/dead-letter/webhooks, POST /api/v1/dead-letter/webhooks/{delivery_id}/replay), audit_events for replay and scheduler-create actions -- LOCKED (v0.6-scheduler-replay, 2026-06-07); final independent lock-gate passed (Franklin PASS); 171 tests; no git tag |
| 6 ✅ | Observability (request_id middleware, structured JSON logs, `GET /api/v1/metrics/summary`, debugging docs), Dockerfile + Docker Compose finalization, GitHub Actions CI (lint / format-check / migrations / test+coverage / migration-check / docker-build), 193 tests at Core Build / 204 at Proof Work / 91% coverage -- Core Build PASS (Noether); Proof Work PASS (Hilbert); Revision Work PASS (Euclid, after Nietzsche FAIL + fix); Portfolio Work PASS (Volta, after Bohr + Darwin fixes); lock-gate -- Fermat FAIL + fix, Plato FAIL + fix, Helmholtz PASS (final independent lock-gate re-verification) -- LOCKED (v0.7-production-ready-backend, 2026-06-07); no git tag. Caveats: no live-DB concurrency proof; no async dispatcher poller; Dockerfile single-stage/root user; live Compose smoke covers health only; tests mocked/faked/in-process; no exactly-once guarantee; actor_id=None; no GitHub Actions run |
