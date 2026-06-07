# ReliableFlow API Examples

## Capstone 0 — Foundation Health Checks

These are the only endpoints implemented in Capstone 0. All other endpoints (jobs, auth, webhooks) are future milestones.

### Liveness probe

```bash
curl -s http://localhost:8000/health/live
# {"status":"ok"}
```

### Readiness probe (backing services up)

```bash
curl -s http://localhost:8000/health/ready
# {"status":"ok","dependencies":{"postgres":"ok","redis":"ok"}}
```

### Readiness probe (backing services down)

When postgres or redis cannot be reached, the endpoint returns HTTP 503:

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health/ready
# 503

curl -s http://localhost:8000/health/ready
# {"status":"degraded","dependencies":{"postgres":"error: ...","redis":"ok"}}
```

## Proof commands (Capstone 0)

```bash
# 1. validate compose file syntax
docker compose config

# 2. dry-run make targets (no execution)
make -n test
make -n lint
make -n dev

# 3. run tests (no live services required — mocked/faked DB sessions and in-process ASGITransport where applicable)
make test

# 4. run linter
make lint

# 5. start only backing services, then hit health endpoints
docker compose up -d postgres redis
make dev &          # runs on :8000
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```

---

## Capstone 1 — Job API + Auth

These examples demonstrate the Capstone 1 vertical slice: API-key authentication and the job create/list/detail API. All examples assume the app is running on `localhost:8000` with a live PostgreSQL database.

### Seed the demo workspace and get an API key

```bash
# Apply migrations first
uv run alembic upgrade head

# Create demo workspace and print the raw API key once
uv run python -m scripts.seed
# Output:
# Workspace slug : demo
# API key        : rfk_<64 hex chars>
# (Store this key — it will not be shown again.)

export API_KEY="rfk_<key from above>"
```

To create additional keys for an existing workspace:

```bash
uv run python -m scripts.create_api_key demo "CI key"
# Workspace : Demo Workspace (demo)
# Key name  : CI key
# API key   : rfk_<64 hex chars>
```

### POST /api/v1/jobs — create a job (201)

Expected status: **HTTP 201**

```bash
# Pretty-print the response body
curl -s -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "send_email", "payload": {"to": "user@example.com", "subject": "Welcome"}}' \
  | python3 -m json.tool
# {
#   "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
#   "workspace_id": "...",
#   "job_type": "send_email",
#   "status": "pending",
#   "payload": {"to": "user@example.com", "subject": "Welcome"},
#   "idempotency_key": null,
#   "created_at": "2026-06-06T12:00:00Z",
#   "updated_at": "2026-06-06T12:00:00Z"
# }

# Check the HTTP status code separately
curl -s -o /dev/null -w "%{http_code}" -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "send_email", "payload": {"to": "user@example.com", "subject": "Welcome"}}'
# 201
```

### POST /api/v1/jobs — create with idempotency_key (201 first, 200 on duplicate)

```bash
# First call — creates the job (201)
curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "generate_report", "payload": {"report_id": 42}, "idempotency_key": "report-42-2026-06-06"}'

# Second call with the same idempotency_key — returns the existing job (200, no duplicate)
curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "generate_report", "payload": {"report_id": 42}, "idempotency_key": "report-42-2026-06-06"}'
# Both calls return the same job id; second response is HTTP 200.
```

### GET /api/v1/jobs — list all jobs

```bash
curl -s http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# {
#   "items": [ { "id": "...", "job_type": "send_email", "status": "pending", ... } ],
#   "total": 1
# }
```

### GET /api/v1/jobs?status=pending — filter by status

```bash
curl -s "http://localhost:8000/api/v1/jobs?status=pending" \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# Returns only jobs with status == "pending"
# Valid values: pending, running, succeeded, failed, dead_letter, canceled
```

### GET /api/v1/jobs/{job_id} — fetch a single job

```bash
JOB_ID="3fa85f64-5717-4562-b3fc-2c963f66afa6"   # from create response

curl -s http://localhost:8000/api/v1/jobs/$JOB_ID \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# HTTP 200 — returns full job object

# Non-existent job:
curl -s -o /dev/null -w "%{http_code}" \
  http://localhost:8000/api/v1/jobs/00000000-0000-0000-0000-000000000000 \
  -H "X-Api-Key: $API_KEY"
# 404
```

### Auth error cases

```bash
# Missing key → 401
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/v1/jobs
# 401

# Invalid key → 401
curl -s http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: rfk_not_a_real_key" \
  | python3 -m json.tool
# {"detail": "Invalid API key"}
# HTTP 401
```

### Validation error cases

```bash
# Empty payload → 422
curl -s -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "send_email", "payload": {}}'
# HTTP 422

# Invalid job_type (spaces not allowed) → 422
curl -s -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "bad type", "payload": {"x": 1}}'
# HTTP 422

# idempotency_key too long (> 255 chars) → 422
curl -s -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"job_type\": \"t\", \"payload\": {\"x\": 1}, \"idempotency_key\": \"$(python3 -c 'print("a"*256)')\"}"
# HTTP 422
```

### Capstone 1 proof command sequence

Run these in order; no live DB is required for lint/test/lock — only the migration SQL step needs a database unless run with `--sql` (offline).

```bash
# Lint
make lint
# Expected: no errors

# Test suite (45 tests — all mocked, no live DB)
make test
# Expected: 45 passed

# Lock file consistency
uv lock --check
# Expected: exit 0 (lock file matches pyproject.toml)

# Confirm Alembic head is known (no live DB needed for heads)
uv run alembic heads
# Expected: one head revision printed

# Offline SQL — shows migration DDL without running it
uv run alembic upgrade head --sql
# Expected: CREATE TABLE statements for workspaces, api_keys, jobs, job_attempts printed to stdout
# (Requires live DB only for actual apply; --sql is purely offline.)
```

---

## Capstone 2 — Worker Processing and Retry System

Capstone 2 adds the worker service, retry/backoff logic, dead-letter promotion, and stuck-job recovery. No new HTTP endpoints are added in this capstone. All worker tests use `AsyncMock` fake database sessions (no live DB required). The migration DDL is verified offline with `--sql`.

### Capstone 2 proof command sequence

```bash
# Lint
make lint
# Expected: All checks passed

# Test suite (80 tests total — all mocked, no live DB)
make test
# Expected: 80 passed
# Breakdown: 14 retry + 20 worker + 18 jobs + 16 transitions + 8 auth + 4 health = 80

# Lock file consistency
uv lock --check
# Expected: exit 0

# Single migration head (0002 chains from 0001)
uv run alembic heads
# Expected: 0002 (head)

# Offline SQL — verifies DDL for new columns and indexes without a live DB
uv run alembic upgrade head --sql
# Expected: ALTER TABLE statements adding priority, run_after, attempt_count,
#           max_attempts, locked_by, locked_until, last_error to jobs;
#           worker_id to job_attempts; CREATE INDEX for idx_jobs_ready and
#           ix_jobs_locked_until.
```

### Import checks

```bash
python -c "from app.services.retry import calculate_retry_delay_seconds, should_dead_letter; print('retry OK')"
python -c "from app.services.worker import WorkerConfig, process_job_once, recover_stuck_jobs; print('worker OK')"
python -c "from app.services.transitions import VALID_TRANSITIONS, apply_transition, InvalidTransitionError; print('transitions OK')"
python -c "from app.services.job_status import is_valid_transition, apply_transition, InvalidTransitionError; print('job_status OK')"
python -c "from app.workers.main import run_worker, is_shutdown_requested; print('worker entrypoint OK')"
```

### Worker/retry logic — high-level Python walkthrough

The following illustrates what the worker does on each poll cycle. This is not a runnable snippet (it requires a real async DB session), but shows the call flow:

```python
from datetime import datetime, timezone
from app.services.worker import WorkerConfig, claim_next_job, process_job_once, recover_stuck_jobs
from app.services.retry import calculate_retry_delay_seconds, should_dead_letter, RETRY_DELAYS_SECONDS

# Retry backoff ladder (seconds): attempt 1=30s, 2=120s, 3=300s, 4+=900s
print(RETRY_DELAYS_SECONDS)  # (30, 120, 300, 900)

# Dead-letter check: True when attempt_count >= max_attempts (default 5)
print(should_dead_letter(5))   # True
print(should_dead_letter(4))   # False

# Delay for attempt 2 with 10s jitter
print(calculate_retry_delay_seconds(2, jitter_seconds=10))  # 130

# WorkerConfig holds identity and lock duration
config = WorkerConfig(worker_id="w-1", lock_seconds=300, jitter_seconds=0)

# process_job_once(db, config) — one poll cycle:
#   1. claim_next_job: SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1 (status=pending, run_after<=now)
#   2. create JobAttempt row (status=running)
#   3. dispatch to handler for job.job_type
#   4a. success → job.status=succeeded, attempt.status=succeeded
#   4b. failure, retryable → job.status=pending (rescheduled), attempt.status=failed
#   4c. failure, max attempts reached → job.status=dead_letter, attempt.status=dead_letter
#   5. clear locked_by/locked_until, commit

# recover_stuck_jobs(db, now) — recovery pass:
#   SELECT status=running AND locked_until < now FOR UPDATE SKIP LOCKED
#   → reset to pending, clear lock fields, commit
#   Returns count of recovered jobs.
```

> **Note:** Worker tests use `AsyncMock` to replace the SQLAlchemy async session. `FOR UPDATE SKIP LOCKED` behavior and real transaction semantics require a live PostgreSQL instance, which is deferred to Capstone 6.

---

## Capstone 3 — Webhook Delivery

Capstone 3 adds webhook endpoint CRUD, signed delivery (HMAC SHA-256), and delivery/attempt inspection routes. All examples assume the API is running on `localhost:8000` and use `X-Api-Key` authentication. No replay or dead-letter re-queue endpoints are implemented in this capstone.

> **Note:** The test suite runs without live DB or live HTTP; DB interactions are mocked and mock-receiver proof is in-process. No live-DB integration test. The async dispatcher poller is not yet wired — deliveries are stored but not dispatched automatically.

### POST /api/v1/webhook-endpoints — create endpoint (raw secret returned once)

```bash
curl -s -X POST http://localhost:8000/api/v1/webhook-endpoints \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Order Events",
    "url": "https://example.com/hooks/orders",
    "event_types": ["job.succeeded", "job.failed"],
    "is_active": true,
    "max_attempts": 5,
    "timeout_seconds": 10
  }' | python3 -m json.tool
# HTTP 201
# {
#   "id": "aabbccdd-1234-5678-abcd-000000000001",
#   "workspace_id": "...",
#   "name": "Order Events",
#   "url": "https://example.com/hooks/orders",
#   "secret": "<64 hex chars>",   <-- raw secret (plain hex, no prefix), shown ONCE; store it now
#   "event_types": ["job.succeeded", "job.failed"],
#   "is_active": true,
#   "max_attempts": 5,
#   "timeout_seconds": 10,
#   "created_at": "2026-06-06T12:00:00Z",
#   "updated_at": "2026-06-06T12:00:00Z"
# }

export ENDPOINT_ID="aabbccdd-1234-5678-abcd-000000000001"
export WHSEC="<64 hex chars from above>"
```

### GET /api/v1/webhook-endpoints — list endpoints (secret masked)

```bash
curl -s http://localhost:8000/api/v1/webhook-endpoints \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# [
#   {
#     "id": "aabbccdd-1234-5678-abcd-000000000001",
#     "secret": "rf_whsec_***",   <-- masked on all list/detail responses
#     ...
#   }
# ]
```

### GET /api/v1/webhook-endpoints/{endpoint_id} — get endpoint detail

```bash
curl -s http://localhost:8000/api/v1/webhook-endpoints/$ENDPOINT_ID \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# HTTP 200 — full endpoint object, secret masked as "rf_whsec_***"
```

### PATCH /api/v1/webhook-endpoints/{endpoint_id} — update endpoint

```bash
curl -s -X PATCH http://localhost:8000/api/v1/webhook-endpoints/$ENDPOINT_ID \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"is_active": false}' \
  | python3 -m json.tool
# HTTP 200 — updated endpoint, is_active: false, secret masked
```

### DELETE /api/v1/webhook-endpoints/{endpoint_id} — delete endpoint

```bash
curl -s -o /dev/null -w "%{http_code}" \
  -X DELETE http://localhost:8000/api/v1/webhook-endpoints/$ENDPOINT_ID \
  -H "X-Api-Key: $API_KEY"
# 204
```

### POST /api/v1/webhook-endpoints/{endpoint_id}/test — send test event

Sends a signed `webhook.test` event to the endpoint URL immediately (live HTTP call).

```bash
curl -s -X POST http://localhost:8000/api/v1/webhook-endpoints/$ENDPOINT_ID/test \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# {"success": true, "status_code": 200, "response_preview": "ok"}
# or on network error:
# {"success": false, "error": "..."}
```

The test request includes these HMAC-signed headers:

```
Content-Type: application/json
X-ReliableFlow-Event: webhook.test
X-ReliableFlow-Delivery-Id: test
X-ReliableFlow-Timestamp: <unix epoch seconds>
X-ReliableFlow-Signature: sha256=<hmac-sha256 of "<timestamp>.<body>">
```

### GET /api/v1/webhook-deliveries — list deliveries

```bash
curl -s "http://localhost:8000/api/v1/webhook-deliveries?status=pending&limit=10" \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# {
#   "items": [
#     {
#       "id": "...",
#       "endpoint_id": "...",
#       "event_type": "job.succeeded",
#       "status": "pending",
#       "attempt_count": 0,
#       "max_attempts": 5,
#       "next_attempt_at": "2026-06-06T12:00:00Z",
#       "created_at": "2026-06-06T12:00:00Z",
#       "updated_at": "2026-06-06T12:00:00Z"
#     }
#   ],
#   "total": 1
# }
# Valid status values: pending, sending, succeeded, failed, dead_letter
```

### GET /api/v1/webhook-deliveries/{delivery_id} — get delivery detail

```bash
DELIVERY_ID="ddddeeee-0000-0000-0000-000000000001"

curl -s http://localhost:8000/api/v1/webhook-deliveries/$DELIVERY_ID \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# HTTP 200 — full delivery object
# HTTP 404 if not found or belongs to a different workspace
```

### GET /api/v1/webhook-deliveries/{delivery_id}/attempts — list delivery attempts

```bash
curl -s http://localhost:8000/api/v1/webhook-deliveries/$DELIVERY_ID/attempts \
  -H "X-Api-Key: $API_KEY" \
  | python3 -m json.tool
# [
#   {
#     "id": "...",
#     "delivery_id": "...",
#     "attempt_number": 1,
#     "request_url": "https://example.com/hooks/orders",
#     "request_headers_json": {"X-ReliableFlow-Signature": "sha256=...", ...},
#     "request_body_hash": "sha256:<hex>",
#     "response_status_code": 200,
#     "response_body_preview": "ok",
#     "error_message": null,
#     "latency_ms": 42,
#     "created_at": "2026-06-06T12:00:05Z"
#   }
# ]
```

### Capstone 3 proof command sequence

```bash
# Lint
make lint
# Expected: All checks passed

# Test suite (117 tests — no live DB; DB/network mocked or in-process)
make test
# Expected: 117 passed

# Lock file consistency
uv lock --check
# Expected: exit 0

# Single migration head (0003 chains from 0002)
uv run alembic heads
# Expected: 0003 (head)

# Offline SQL — verifies DDL for webhook tables without a live DB
uv run alembic upgrade head --sql
# Expected: CREATE TABLE statements for webhook_endpoints, webhook_deliveries,
#           webhook_delivery_attempts; associated indexes

# Import checks
python -c "from app.models.webhook import WebhookEndpoint, WebhookDelivery, WebhookDeliveryAttempt; print('webhook models OK')"
python -c "from app.services.webhook_delivery_service import sign_payload, verify_signature, generate_hmac_secret; print('webhook service OK')"
python -c "from app.api.routes.webhook_endpoints import router; print('webhook_endpoints router OK')"
python -c "from app.api.routes.webhook_deliveries import router; print('webhook_deliveries router OK')"
```

---

## Capstone 4 -- Idempotency Race Hardening, Tenant Isolation, API-Key Auth Docs

Capstone 4 adds atomic idempotency hardening (IntegrityError recovery), explicit
cross-workspace tenant isolation tests, and API-key auth docs. No new HTTP endpoints
are added. No new Alembic migration is needed (the partial unique index on
`(workspace_id, idempotency_key)` was already created in `0001`).

> **Important caveats:**
> - IntegrityError race recovery is exercised via mocked `IntegrityError` injection in
>   tests, NOT by live concurrent HTTP requests to a real PostgreSQL instance.
> - Tenant isolation tests verify query shape (WHERE clause presence) and route behavior
>   (404 for cross-workspace access) using mocked DB sessions, NOT two real workspaces
>   against a live database.
> - Live-DB concurrency proof and live tenant isolation proof are deferred to Capstone 6.
> - The implementation uses application-layer `IntegrityError` catch + rollback +
>   re-fetch. It does NOT use `INSERT ... ON CONFLICT` SQL syntax.

### POST /api/v1/jobs with idempotency_key -- sequential duplicate (201 then 200)

In the common case (no concurrent race), the application pre-checks for an existing row
before inserting. A duplicate `idempotency_key` in the same workspace returns the
existing job with HTTP 200.

```bash
export API_KEY="rfk_<your key>"

# First request -- creates the job (201)
curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "send_invoice", "payload": {"invoice_id": 99}, "idempotency_key": "inv-99-2026-06-07"}'
# {"id": "...", "status": "pending", ...}
# HTTP 201

# Second request with the same idempotency_key -- returns existing job (200)
curl -s -w "\nHTTP %{http_code}\n" -X POST http://localhost:8000/api/v1/jobs \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_type": "send_invoice", "payload": {"invoice_id": 99}, "idempotency_key": "inv-99-2026-06-07"}'
# {"id": "...", "status": "pending", ...}   <-- same job id as first response
# HTTP 200
```

Both responses return the same job object. The second call does not create a new job.

### IntegrityError race recovery path (mocked test coverage only)

Under concurrent duplicate requests (two threads hitting the pre-check simultaneously
before either commits), both may pass the application-layer check and attempt INSERT.
The second insert raises an `IntegrityError` from the partial unique index. The handler:

1. Rolls back the failed transaction.
2. Re-fetches the existing row filtered by `(workspace_id, idempotency_key)`.
3. Returns the existing job as HTTP 200.

This path is covered by `tests/test_jobs.py::test_idempotency_atomic_conflict_returns_200`
and `test_concurrent_idempotency_simulation_no_500`, which inject a mocked
`IntegrityError`. Live concurrent proof is NOT provided in Capstone 4.

### Tenant isolation behavior (mocked test coverage only)

A job or webhook resource created in workspace A is NOT visible from workspace B's API
key. Attempts to access it return HTTP 404. This is enforced by a `workspace_id` filter
in every query WHERE clause.

```bash
# Workspace A key can see its own job:
curl -s http://localhost:8000/api/v1/jobs/$JOB_ID -H "X-Api-Key: $KEY_A"
# HTTP 200

# Workspace B key gets 404 for the same job_id:
curl -s http://localhost:8000/api/v1/jobs/$JOB_ID -H "X-Api-Key: $KEY_B"
# HTTP 404
```

The above behavior is verified by mocked tests only. Live two-workspace proof against a
real database is deferred to Capstone 6.

### X-Api-Key auth contract

All protected routes require the `X-Api-Key` header. See `docs/api_key_auth.md` for full
documentation. Quick reference:

```bash
# Valid key -- proceeds to the endpoint
curl -s http://localhost:8000/api/v1/jobs -H "X-Api-Key: rfk_<64 hex chars>"

# Missing key -- 401
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/v1/jobs
# 401

# Revoked key -- 401 (is_revoked=true in api_keys table)
curl -s http://localhost:8000/api/v1/jobs -H "X-Api-Key: rfk_<revoked key>"
# {"detail": "Invalid API key"}
# HTTP 401
```

### Capstone 4 proof command sequence

```bash
# Lint
make lint
# Expected: All checks passed!

# Full test suite (130 tests -- no live DB)
make test
# Expected: 130 passed
# Breakdown vs Capstone 3: +2 idempotency tests, +11 tenant isolation tests

# Lock file consistency
uv lock --check
# Expected: exit 0

# Migration head (unchanged from Capstone 3 -- no new migration in Capstone 4)
uv run alembic heads
# Expected: 0003 (head)

# Offline DDL (unchanged schema)
uv run alembic upgrade head --sql
# Expected: same DDL as Capstone 3 (no Capstone 4 schema changes)

# Targeted run of Capstone 4 test files
uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py
# Expected: 31 passed (20 job tests + 11 tenant isolation tests)
```
