# ReliableFlow — Background Jobs & Webhook Delivery Platform

ReliableFlow is a planned backend platform for submitting background jobs, processing them asynchronously, delivering signed webhooks, retrying failures safely, inspecting delivery attempts, replaying dead-letter jobs, and monitoring queue health.

**Current state -- Capstone 5 LOCKED as v0.6-scheduler-replay (2026-06-07); final independent lock-gate passed (Franklin PASS):** Capstones 0–5 are locked. Capstone 5 adds: `scheduled_jobs` table and `ScheduledJob` model, schedule CRUD API (`POST/GET/PATCH/DELETE /api/v1/schedules`), scheduler poll loop (`app/scheduler/main.py`) with duplicate-run prevention via idempotency key (`schedule_id:scheduled_run_time`), dead-letter job replay (`GET /api/v1/dead-letter/jobs`, `POST /api/v1/dead-letter/jobs/{job_id}/replay`), dead-letter webhook replay (`GET /api/v1/dead-letter/webhooks`, `POST /api/v1/dead-letter/webhooks/{delivery_id}/replay`), `audit_events` table recording scheduler-create and replay actions, and migration `0004`. 171 tests pass. Verifier chain: Core Build -- Newton PASS; Proof Work -- Copernicus PASS; Pre-Revision Summary -- Wegener PASS; Revision Work -- Boyle PASS; Portfolio Work -- Socrates PASS; final independent lock-gate -- Franklin PASS. Release label `v0.6-scheduler-replay` is a documentation lock-boundary label only; no git tag was created. Lock-gate log: [docs/implementation-logs/capstone-5/2026-06-07-capstone-5-lock.md](docs/implementation-logs/capstone-5/2026-06-07-capstone-5-lock.md). Observability (request_id middleware, structured logs, metrics endpoint) remains Capstone 6. **Historical context -- Capstone 4 LOCKED as v0.5-saas-hardening (Mill PASS, 2026-06-07):** idempotency race hardening (IntegrityError recovery against existing partial unique index), cross-workspace tenant isolation tests (11 tests), API-key auth docs; 130 tests at that lock. **Historical context -- Capstone 3 locked as v0.4-webhook-delivery (Aristotle PASS, 2026-06-06):** webhook endpoint CRUD, HMAC SHA-256 signed delivery, delivery/attempt inspection routes, mock receiver HMAC verification; 117 tests at that lock. **Ongoing caveats (not resolved in Capstone 5):** test suite uses mocked/faked DB sessions and in-process ASGITransport; no live-DB or live-HTTP integration test/proof; `FOR UPDATE SKIP LOCKED` live concurrency proof deferred to Capstone 6; migration DDL verified offline only; default job handlers are no-ops; recovery does not charge the attempt budget; no async dispatcher poller wired; deliveries are created/stored but not automatically dispatched; no exactly-once guarantee; actor_id=None for replay audit events; scheduler IntegrityError race may retry next tick without advancing next_run_at.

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

## Running Local Checks (through Capstone 5)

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
make test    # pytest -- 171 tests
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
| 6 | Observability (request_id middleware, structured JSON logs, metrics endpoint, debugging docs), Docker Compose finalization, GitHub Actions CI, portfolio polish |
