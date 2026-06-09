# ReliableFlow Architecture (Capstone 7)

## System Diagram

```mermaid
graph TD
    Browser["Reviewer Browser"] -->|"HTTP :4173"| AdminSPA["Admin Dashboard SPA\nfrontend/admin\nRoutes: /, /jobs, /jobs/:id, /webhook-endpoints, /deliveries, /dead-letter, /schedules"]
    Client["Client / curl"] -->|"X-Api-Key header"| API

    subgraph Docker Compose / CI
        API["FastAPI API\napp/main.py\n:8000"]
        Worker["Worker Service\napp/workers/main.py"]
        Scheduler["Scheduler Service\napp/scheduler/main.py"]
        PG[("PostgreSQL 16\n:5432")]
        Redis[("Redis 7\n:6379")]
        MockRX["Mock Receiver\nmock_receiver/app.py\n:9000"]
    end

    API -->|"async SQLAlchemy"| PG
    API -->|"health check"| Redis
    Worker -->|"claim / update jobs"| PG
    Worker -->|"create_deliveries_for_job (stores WebhookDelivery rows)"| PG
    Scheduler -->|"poll schedules / create jobs"| PG
    API -->|"test-fire / manual deliver_webhook"| MockRX

    subgraph API Middleware
        ReqID["Request-ID Middleware\napp/core/request_context.py\nServer-generated: req_ + random hex\nClient-supplied value echoed as-is"]
    end

    AdminSPA -->|"X-Api-Key header; `/api/v1/*` routes via Vite proxy"| API
    Client --> ReqID --> API
```

## Component Table

| Component | Path | Role |
|---|---|---|
| API entrypoint | `app/main.py` | FastAPI app; mounts all routers; wires request-id middleware |
| Request-ID middleware | `app/core/request_context.py` | Generates a `req_`-prefixed random hex `X-Request-ID` on every request (or echoes a client-supplied value); echoes the ID in the response header |
| Structured JSON logging | `app/core/logging.py` | JSON log formatter; worker/scheduler/webhook paths emit structured fields |
| Config | `app/core/config.py` | Pydantic-settings; reads `.env` |
| DB base | `app/db/base.py` | SQLAlchemy `DeclarativeBase` |
| DB session | `app/db/session.py` | Async engine + session factory (asyncpg) |
| Auth dependency | `app/api/deps.py` | `require_workspace` -- reads `X-Api-Key`, SHA-256 hash lookup |
| Security helpers | `app/core/security.py` | `hash_api_key`, `verify_api_key` |
| Health routes | `app/api/routes/health.py` | `GET /health/live`, `GET /health/ready` (Postgres + Redis checks) |
| Job routes | `app/api/routes/jobs.py` | `POST/GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`; idempotency race recovery |
| Schedule routes | `app/api/routes/schedules.py` | `POST/GET/PATCH/DELETE /api/v1/schedules` |
| Webhook endpoint routes | `app/api/routes/webhook_endpoints.py` | CRUD + test-fire; secret masked on reads |
| Webhook delivery routes | `app/api/routes/webhook_deliveries.py` | List/detail/attempts for `WebhookDelivery` |
| Dead-letter routes | `app/api/routes/dead_letter.py` | Job replay + webhook replay routes |
| Metrics routes | `app/api/routes/metrics.py` | `GET /api/v1/metrics/summary` -- workspace-scoped job/delivery counts |
| Transition service | `app/services/transitions.py` | `VALID_TRANSITIONS` dict + `is_valid_transition`; canonical state machine |
| Worker service | `app/services/worker.py` | `claim_next_job` (SKIP LOCKED), `process_job_once`, `recover_stuck_jobs` |
| Retry service | `app/services/retry.py` | Pure retry/backoff math; four-step exponential ladder |
| Webhook delivery service | `app/services/webhook_delivery_service.py` | HMAC signing/verification, `deliver_webhook`, `create_deliveries_for_job` |
| Worker entrypoint | `app/workers/main.py` | Async poll loop; SIGTERM/SIGINT graceful shutdown |
| Scheduler entrypoint | `app/scheduler/main.py` | Polls active schedules; creates jobs with idempotency key `schedule_id:run_time` |
| Seed script | `scripts/seed.py` | Creates `demo` workspace; prints raw API key once |
| Key script | `scripts/create_api_key.py` | Creates additional keys for an existing workspace |
| Demo script (C5) | `scripts/capstone5_demo_flow.sh` | curl demo for schedule CRUD, dead-letter replay |
| Demo script (C6) | `scripts/capstone6_demo_flow.sh` | curl demo for health, request-id echo, metrics, CI commands |
| Mock receiver | `mock_receiver/app.py` | Minimal FastAPI server that verifies HMAC signatures for local testing |
| Admin dashboard SPA | `frontend/admin` | React + TypeScript + Vite frontend for portfolio review: queue overview, jobs, job detail, webhook endpoints, deliveries, dead-letter queue, and schedules; mock/demo mode when no key is configured |
| Alembic migrations | `alembic/versions/` | Four chained migrations (0001-0004) covering all tables |
| Dockerfile | `Dockerfile` | Single-stage python:3.13-slim build |
| Docker Compose | `docker-compose.yml` | api / worker / scheduler / postgres / redis / mock-receiver services |
| GitHub Actions CI | `.github/workflows/ci.yml` | Three jobs: `test`, `migration-check`, `docker-build` |

## Database Models

| Model | Table | Added | Notes |
|---|---|---|---|
| `Workspace` | `workspaces` | C1 | Tenant root; `slug`, `name` |
| `ApiKey` | `api_keys` | C1 | SHA-256 `key_hash`, `workspace_id` FK, `is_revoked` |
| `Job` | `jobs` | C1 | `job_type`, `payload`, `status` enum, `idempotency_key`, `workspace_id` FK; C2 adds retry/lock columns; partial unique index `(workspace_id, idempotency_key)` |
| `JobAttempt` | `job_attempts` | C1 | `job_id` FK, attempt metadata; `worker_id` added in C2 |
| `WebhookEndpoint` | `webhook_endpoints` | C3 | `workspace_id` FK, `url`, `secret` (HMAC key, masked on reads), `event_types` JSONB, `is_active` |
| `WebhookDelivery` | `webhook_deliveries` | C3 | `workspace_id` FK, `job_id` FK, `endpoint_id` FK, `status`, `attempt_count`, `next_attempt_at` |
| `WebhookDeliveryAttempt` | `webhook_delivery_attempts` | C3 | `delivery_id` FK, per-attempt HTTP status, response body, latency |
| `ScheduledJob` | `scheduled_jobs` | C5 | `workspace_id` FK, `name`, `cron_expression`, `is_active`, `next_run_at`, `job_type`, `payload_template_json` |
| `AuditEvent` | `audit_events` | C5 | `workspace_id` FK, `actor_type`, `actor_id` (nullable), `event_type`, `entity_type`, `entity_id`, `metadata_json` |

## API Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health/live` | None | Liveness probe |
| GET | `/health/ready` | None | Readiness probe (Postgres + Redis) |
| POST | `/api/v1/jobs` | X-Api-Key | Create job; 201 new / 200 on idempotency match |
| GET | `/api/v1/jobs` | X-Api-Key | List workspace jobs; `?status=` filter |
| GET | `/api/v1/jobs/{id}` | X-Api-Key | Fetch single job; 404 on miss |
| POST | `/api/v1/schedules` | X-Api-Key | Create schedule with cron expression |
| GET | `/api/v1/schedules` | X-Api-Key | List workspace schedules |
| GET | `/api/v1/schedules/{id}` | X-Api-Key | Fetch single schedule |
| PATCH | `/api/v1/schedules/{id}` | X-Api-Key | Update name, is_active, cron_expression |
| DELETE | `/api/v1/schedules/{id}` | X-Api-Key | Delete schedule; 204 |
| POST | `/api/v1/webhook-endpoints` | X-Api-Key | Create endpoint; 201; raw secret returned once |
| GET | `/api/v1/webhook-endpoints` | X-Api-Key | List endpoints; secret masked |
| GET | `/api/v1/webhook-endpoints/{id}` | X-Api-Key | Fetch endpoint; secret masked |
| PATCH | `/api/v1/webhook-endpoints/{id}` | X-Api-Key | Update endpoint fields |
| DELETE | `/api/v1/webhook-endpoints/{id}` | X-Api-Key | Delete endpoint; 204 |
| POST | `/api/v1/webhook-endpoints/{id}/test` | X-Api-Key | Send signed test event to endpoint URL |
| GET | `/api/v1/webhook-deliveries` | X-Api-Key | List deliveries; `?status=` filter |
| GET | `/api/v1/webhook-deliveries/{id}` | X-Api-Key | Fetch delivery; 404 on miss |
| GET | `/api/v1/webhook-deliveries/{id}/attempts` | X-Api-Key | List per-delivery attempts |
| GET | `/api/v1/dead-letter/jobs` | X-Api-Key | List dead-letter jobs for workspace |
| POST | `/api/v1/dead-letter/jobs/{id}/replay` | X-Api-Key | Replay dead-letter job -> pending; writes audit event |
| GET | `/api/v1/dead-letter/webhooks` | X-Api-Key | List dead-letter webhook deliveries |
| POST | `/api/v1/dead-letter/webhooks/{id}/replay` | X-Api-Key | Replay dead-letter delivery -> pending; writes audit event |
| GET | `/api/v1/metrics/summary` | X-Api-Key | Workspace-scoped job + delivery counts by status |

## Authentication Flow

1. Client sends `X-Api-Key: rfk_<64 hex chars>` header.
2. `require_workspace` dependency SHA-256 hashes the key and queries `api_keys`.
3. Missing key, hash mismatch, or `is_revoked=true` -- 401.
4. Valid key -- `Workspace` object injected into route handler.

## Request-ID Middleware (Capstone 6)

- `app/core/request_context.py` generates a server-side `X-Request-ID` of the form `req_<random hex>` (via `secrets.token_hex`) on every incoming request that does not already carry one.
- If the client supplies an `X-Request-ID` header, that value is accepted and echoed back unchanged.
- The same ID is echoed in the HTTP response as `X-Request-ID`.
- Structured log lines from the request path can include `request_id` for end-to-end trace correlation.

## Job State Machine

```
pending -> running -> succeeded
                   -> failed -> pending  (retry, up to max_attempts)
                             -> dead_letter (max_attempts exhausted)
dead_letter -> pending  (replay, Capstone 5)
pending -> canceled
running -> canceled
```

Canonical transitions are defined in `app/services/transitions.py`.

## Worker Processing (Capstone 2)

- **`claim_next_job`** -- `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1` on `status=pending AND run_after<=now`, ordered by `priority DESC, created_at ASC`. Sets `status=running`, increments `attempt_count`, sets `locked_by`/`locked_until`.
- **`process_job_once`** -- claim -> create `JobAttempt` -> dispatch -> success/retry/dead-letter branch -> clear lock -> commit.
- **`recover_stuck_jobs`** -- resets `status=running AND locked_until < now` rows back to `pending`.
- Retry math in `app/services/retry.py`: `RETRY_DELAYS_SECONDS = (30, 120, 300, 900)`.

## Scheduler (Capstone 5)

`app/scheduler/main.py` polls active `ScheduledJob` rows, computes the due window, and creates a `Job` row using idempotency key `f"{schedule.id}:{scheduled_run_time.isoformat()}"`. The partial unique index on `(workspace_id, idempotency_key)` plus an application-layer pre-check prevent duplicate job creation on restart or race. An `IntegrityError` catch provides a second guard; on race the schedule is retried on the next tick.

## Webhook HMAC Signing (Capstone 3)

| Header | Value |
|---|---|
| `X-ReliableFlow-Event` | Event type string (e.g., `job.succeeded`) |
| `X-ReliableFlow-Delivery-Id` | UUID of the `WebhookDelivery` row |
| `X-ReliableFlow-Timestamp` | Unix epoch seconds as a string |
| `X-ReliableFlow-Signature` | `sha256=<hmac-sha256 hex>` |

Signature payload: `<timestamp>.<raw body bytes>`. Receivers must validate using `hmac.compare_digest`. Raw endpoint secret is 64 hex chars; read responses mask it as `rf_whsec_***`.

## Metrics Endpoint (Capstone 6)

`GET /api/v1/metrics/summary` returns workspace-scoped aggregate counts:

```json
{
  "workspace_id": "...",
  "jobs_by_status": {"pending": 3, "running": 1, "dead_letter": 2},
  "webhook_deliveries_by_status": {"pending": 5, "succeeded": 4, "dead_letter": 1},
  "schedules_by_status": {"active": 6, "inactive": 2},
  "dead_letter_jobs": 2,
  "dead_letter_webhooks": 1,
  "totals": {"jobs": 6, "webhook_deliveries": 10, "schedules": 8}
}
```

No external metrics store required; counts are SQL aggregates against the primary Postgres DB.

## CI Pipeline (Capstone 6)

`.github/workflows/ci.yml` defines three jobs:

| Job | What it does |
|---|---|
| `test` | ruff lint + format-check; Alembic migrations against a live Postgres service container; pytest with coverage upload |
| `migration-check` | `alembic heads` + `alembic upgrade head --sql` (offline DDL) |
| `docker-build` | `docker build` -- confirms image builds without errors |

## Docker Compose Services (Capstone 6)

| Service | Image | Port |
|---|---|---|
| `api` | local build | 8000 |
| `worker` | local build | -- |
| `scheduler` | local build | -- |
| `postgres` | postgres:16-alpine | 5432 |
| `redis` | redis:7-alpine | 6379 |
| `mock-receiver` | local build | 9000 |
| `migrate` | local build (profile: migrate) | -- |

## Known Limitations and Honest Caveats

- **No live-DB concurrency proof.** `FOR UPDATE SKIP LOCKED` behavior is verified via compiled SQL inspection only, not against a live PostgreSQL instance. All tests use mocked/faked DB sessions and in-process ASGITransport.
- **No async webhook dispatcher poller.** `deliver_webhook` exists in the service layer and is callable, but is not wired to a background loop. Replayed deliveries return to `pending` but are not auto-dispatched.
- **No exactly-once guarantee.** ReliableFlow targets retry-safe, idempotent delivery, not true exactly-once delivery.
- **Migration DDL verified offline only.** `alembic upgrade head --sql` confirms DDL; no live-DB migration was run in CI for this milestone.
- **Dockerfile is single-stage with root user.** Multi-stage build and non-root user are not implemented.
- **`actor_id=None` for replay audit events.** `require_workspace` yields a `Workspace`, not an `ApiKey`; UUID extraction deferred.
- **Scheduler IntegrityError race path.** On conflict, rollback reverts `next_run_at`; schedule is retried on the next tick -- no exactly-once scheduler guarantee.
