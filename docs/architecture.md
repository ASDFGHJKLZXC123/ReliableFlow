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
| Webhook endpoint routes | `app/api/routes/webhook_endpoints.py` | CRUD + test-fire for `WebhookEndpoint`; secret masked on all reads except create |
| Webhook delivery routes | `app/api/routes/webhook_deliveries.py` | List/detail/attempts for `WebhookDelivery` |
| Webhook delivery service | `app/services/webhook_delivery_service.py` | `generate_hmac_secret`, `sign_payload`, `verify_signature`, `classify_response`, `deliver_webhook` |
| Mock receiver | `mock_receiver/app.py` | Minimal FastAPI receiver that verifies HMAC signatures for local testing |

## Database Models (Capstone 1 + Capstone 2 + Capstone 3)

| Model | Table | Notes |
|---|---|---|
| `Workspace` | `workspaces` | Tenant root; `slug`, `name` |
| `ApiKey` | `api_keys` | `key_hash` (SHA-256), `workspace_id` FK, `is_revoked` flag (`api_keys.is_revoked`) |
| `Job` | `jobs` | `job_type`, `payload`, `status` enum, `idempotency_key`, `workspace_id` FK; Capstone 2 adds: `priority`, `run_after`, `attempt_count`, `max_attempts`, `locked_by`, `locked_until`, `last_error`; `idx_jobs_ready` index |
| `JobAttempt` | `job_attempts` | `job_id` FK, attempt metadata; `worker_id` added in Capstone 2; populated by `process_job_once` |
| `WebhookEndpoint` | `webhook_endpoints` | `workspace_id` FK, `name`, `url`, `secret` (HMAC key, masked on reads), `event_types` (JSONB), `is_active`, `max_attempts`, `timeout_seconds`; added in Capstone 3 |
| `WebhookDelivery` | `webhook_deliveries` | `workspace_id` FK, `job_id` FK, `endpoint_id` FK, `event_type`, `status`, `payload_json`, `next_attempt_at`, `attempt_count`, `max_attempts`; added in Capstone 3 |
| `WebhookDeliveryAttempt` | `webhook_delivery_attempts` | `delivery_id` FK, `attempt_number`, `request_url`, `request_headers_json`, `request_body_hash`, `response_status_code`, `response_body_preview`, `error_message`, `latency_ms`; added in Capstone 3 |

## Job Status Enum

```
pending → running → succeeded
                 → failed → pending (retry, Capstone 2)
                          → dead_letter (max attempts, Capstone 2)
pending → canceled
running → canceled
```

Canonical transitions are defined in `app/services/transitions.py`.

## API Endpoints (Capstone 1 + Capstone 3)

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health/live` | None | Liveness probe |
| GET | `/health/ready` | None | Readiness probe (Postgres + Redis) |
| POST | `/api/v1/jobs` | `X-Api-Key` | Create job; 201 new, 200 on idempotency match |
| GET | `/api/v1/jobs` | `X-Api-Key` | List jobs for workspace; `?status=` filter |
| GET | `/api/v1/jobs/{job_id}` | `X-Api-Key` | Fetch single job; 404 on miss |
| POST | `/api/v1/webhook-endpoints` | `X-Api-Key` | Create endpoint; 201; raw secret returned once |
| GET | `/api/v1/webhook-endpoints` | `X-Api-Key` | List endpoints; secret masked as `rf_whsec_***` |
| GET | `/api/v1/webhook-endpoints/{id}` | `X-Api-Key` | Fetch endpoint; secret masked |
| PATCH | `/api/v1/webhook-endpoints/{id}` | `X-Api-Key` | Update endpoint fields; secret masked |
| DELETE | `/api/v1/webhook-endpoints/{id}` | `X-Api-Key` | Delete endpoint; 204 |
| POST | `/api/v1/webhook-endpoints/{id}/test` | `X-Api-Key` | Send signed test event to endpoint URL |
| GET | `/api/v1/webhook-deliveries` | `X-Api-Key` | List deliveries; `?status=` filter; pagination |
| GET | `/api/v1/webhook-deliveries/{id}` | `X-Api-Key` | Fetch single delivery; 404 on miss |
| GET | `/api/v1/webhook-deliveries/{id}/attempts` | `X-Api-Key` | List attempts for a delivery |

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

## Webhook HMAC Signing (Capstone 3)

Every webhook delivery request includes the following headers:

| Header | Value |
|---|---|
| `X-ReliableFlow-Event` | Event type string (e.g., `job.succeeded`) |
| `X-ReliableFlow-Delivery-Id` | UUID of the `WebhookDelivery` row |
| `X-ReliableFlow-Timestamp` | Unix epoch seconds as a string |
| `X-ReliableFlow-Signature` | `sha256=<hmac-sha256 hex>` |

Signature payload: `<timestamp>.<raw body bytes>`. The HMAC key is the plain 64 hex char endpoint secret (as returned by `generate_hmac_secret`; no prefix). Read responses show the secret masked as `rf_whsec_***`. Receivers must validate `X-ReliableFlow-Signature` using `hmac.compare_digest` to prevent timing attacks.

`app/services/webhook_delivery_service.py` exports `sign_payload(secret, timestamp, body)` and `verify_signature(secret, timestamp, body, header_value)`.

## Capstone 4 Hardening Notes

### Idempotency Race Recovery (job create)

`POST /api/v1/jobs` retains the application-layer pre-check (read-then-write) for the common case and wraps the INSERT commit in an `IntegrityError` catch:

1. On conflict: session is rolled back.
2. A tenant-scoped re-fetch (`WHERE workspace_id = ... AND idempotency_key = ...`) retrieves the existing row.
3. The existing row is returned as HTTP 200.

No `INSERT ... ON CONFLICT` clause is used; recovery is at the application layer only. The existing partial unique index `(workspace_id, idempotency_key)` (created in migration `0001`) enforces uniqueness at the database level. Live-DB concurrency proof is deferred to Capstone 6.

### Tenant Isolation

All job and webhook queries already filter by `workspace_id`. `tests/test_tenant_isolation.py` makes this explicit with 11 cross-workspace tests covering job create/list/detail and webhook endpoint/delivery routes. Tests use mocked DB sessions; no live two-workspace proof exists yet.

### API Key Auth (`X-Api-Key` / `api_keys.is_revoked`)

Full contract documented in `docs/api_key_auth.md`. Key points:

- Header: `X-Api-Key: rfk_<64 hex chars>`
- Storage: SHA-256 hash only; raw key shown once, never stored.
- Revocation: `api_keys.is_revoked` boolean; revoked keys return 401.
- No `Authorization: Bearer` alias in Capstone 4; kept as a future option.

## Capstone 3 Caveats

- The suite uses mocked DB sessions and in-process transports (`ASGITransport`). No live-DB or live-HTTP integration test.
- The async dispatcher poller is not yet implemented. `deliver_webhook` exists in the service but is not wired to a background loop.
- No replay or dead-letter re-queue endpoint in this capstone.
- Migration `0003` DDL verified offline only (`alembic upgrade head --sql`).
- `mock_receiver/app.py` HMAC verification is covered in-process via `ASGITransport` (valid and invalid signature cases). No live HTTP receiver proof.

## Future Boundaries

The following are out of scope for Capstone 3 and will be added in later capstones:

- Async dispatcher poller / dead-letter replay endpoint (Capstone 4+)
- Idempotency race hardening and scheduler service (Capstone 4+)
- Structured logs, metrics endpoint, audit events, CI/CD (Capstone 5–6)
- Live-DB concurrency tests for `FOR UPDATE SKIP LOCKED` (Capstone 6)
