# Capstone 3 Pre-Build Scope Log

**Date:** 2026-06-06
**Deliverable:** v0.4-webhook-delivery
**Status:** Planning — no implementation code written

---

## 1. Starting State

Capstone 2 is locked at commit `35afc27`; release label/deliverable: `v0.3-worker-retry`. No git tag of that name has been verified to exist in the repository.

Verified state at lock:
- 80 tests passing
- Alembic head: `0002`
- Worker loop implemented with PostgreSQL `FOR UPDATE SKIP LOCKED` job claiming
- Retry/backoff with exponential delay and jitter
- Dead-letter transition after max attempts
- Stuck job recovery (expired lock re-queues to pending)
- Job attempt history written per attempt
- `app/services/transitions.py` is the canonical transition policy authority; `app/services/job_status.py` is a compatibility re-export only and must not be treated as the source of truth

What does NOT exist beyond placeholders:
- No `webhook_endpoints` table or model
- No `webhook_deliveries` table or model
- No `webhook_delivery_attempts` table or model
- No webhook CRUD routes
- No HTTP delivery service
- No HMAC signature generation
- No migration `0003`
- Mock receiver exists structurally but does not verify signatures

Known gap carried from Capstone 2: no live DB row-lock proof or concurrency stress test exists. Worker correctness is covered by unit tests using mocked `AsyncMock` — not by live DB row-lock, concurrent-worker integration, or concurrency proof tests. No live DB worker integration test was run.

---

## 2. Capstone 3 Goal

Turn the job queue into a signed webhook delivery platform.

After Capstone 3:
- Workspace owners can register named webhook endpoints with a secret and event type filter.
- When an eligible job completes, `webhook_deliveries` rows are created for matching active endpoints.
- A delivery worker sends signed HTTP POST requests to each endpoint.
- Every attempt is recorded in `webhook_delivery_attempts`.
- Retryable failures (5xx, timeout, network error, 408, 429) are retried up to `max_attempts`.
- Permanent failures (400, 401, 403, 404) do not retry.
- Deliveries that exhaust `max_attempts` transition to `dead_letter`.
- The mock receiver validates HMAC signatures.
- Delivery list, detail, and attempt history endpoints are exposed under existing X-Api-Key workspace auth.

---

## 3. Strict In-Scope Work

### 3.1 Webhook Endpoint Table, Model, Schema, and CRUD

**Routes:** `POST /api/v1/webhook-endpoints`, `GET /api/v1/webhook-endpoints`, `GET /api/v1/webhook-endpoints/{endpoint_id}`, `PATCH /api/v1/webhook-endpoints/{endpoint_id}`, `DELETE /api/v1/webhook-endpoints/{endpoint_id}`, `POST /api/v1/webhook-endpoints/{endpoint_id}/test`

The `/test` route sends a synthetic test delivery to the registered URL using mocked `httpx` in tests (via `respx`). It is in scope for Capstone 3 and must be covered by at least one integration test.

**Auth:** Existing X-Api-Key workspace dependency — no new auth layer.

**Behavior:**
- On create, generate a random HMAC secret. Return the raw secret once in the creation response only. Store it in plaintext in the `webhook_endpoints` table (the secret is not a user credential; it is a signing key shared with the receiver). Do NOT expose the raw secret again in list/detail responses — return a masked indicator only.
- Validate that `url` is a valid HTTP/HTTPS URL. Block localhost/loopback in production mode. For test and dev environments, URL validation will use the existing `reliableflow_env` setting (e.g., `reliableflow_env=test` or `reliableflow_env=dev`) to permit loopback URLs — no new dedicated settings flag is required. If a named flag is warranted, it must be added as part of Capstone 3 implementation work and documented in the implementation log.
- `event_types` is a JSONB array of strings, e.g. `["job.succeeded", "job.failed"]`.
- `is_active` defaults to `true`. Inactive endpoints are skipped during delivery creation.
- `max_attempts` defaults to 5. `timeout_seconds` defaults to 10.

### 3.2 Webhook Deliveries and Delivery Attempts Tables, Models, Schemas

Two new tables: `webhook_deliveries` and `webhook_delivery_attempts`.

See Section 5 for proposed schema fields.

### 3.3 Delivery Creation After Eligible Job Completion

After a job transitions to `succeeded` (and possibly `failed` for endpoints subscribed to `job.failed`), the job runner creates `webhook_delivery` rows for all active endpoints in the same workspace whose `event_types` list includes the matching event.

**Implementation review note:** The exact integration point (inside the job runner vs. a post-processing hook) must be confirmed during Core Build. If the job runner becomes too large, extraction to a `webhook_service.create_deliveries_for_job` function is preferred.

**Note:** `webhook.send` as a dispatched job type is proposed Capstone 3 implementation work — it is NOT currently supported. The current default handlers at lock are `email.mock_send` and `report.generate` only. If `webhook.send` is wired up during Core Build, that decision must be documented in the implementation log.

### 3.4 HTTP Delivery Service with httpx

`app/services/webhook_service.py` (or a dedicated `app/services/webhook_delivery_service.py`) will:
- Accept a `webhook_delivery` row.
- Build the request payload from `payload_json`.
- Generate the HMAC signature (see 3.5).
- Send HTTP POST with `httpx.AsyncClient` using `timeout_seconds` from the endpoint.
- Record a `webhook_delivery_attempt` row with: endpoint URL, status code, response body preview (first 500 chars), error message, latency ms, request body hash (SHA-256 hex of the raw body), attempt number, created timestamp.
- Apply the retry/failure classification (see 3.6) and update the delivery's `status` and `next_attempt_at`.

### 3.5 HMAC SHA-256 Signature Generation and Verification Contract

**Signing:**
```
timestamp = unix epoch seconds as string
signature_payload = timestamp + "." + raw_body_bytes
signature = HMAC-SHA256(endpoint_secret, signature_payload)
header = "sha256=" + hex(signature)
```

**Request headers added:**
```
X-ReliableFlow-Event: <event_type>
X-ReliableFlow-Delivery-Id: <delivery_id>
X-ReliableFlow-Timestamp: <unix_timestamp>
X-ReliableFlow-Signature: sha256=<hmac_hex>
```

**Verification contract (for mock receiver and unit tests):**
```python
expected = hmac.new(secret.encode(), (timestamp + "." + body).encode(), sha256).hexdigest()
assert "sha256=" + expected == header_value
```

The secret used for signing is the raw secret stored in `webhook_endpoints.secret`. It is never logged or included in any API response after the creation call.

### 3.6 Retry and Permanent Failure Classification

| HTTP Result | Behavior |
|---|---|
| 2xx | `succeeded` — no retry |
| 400 | Permanent failure — `failed`, no retry |
| 401 | Permanent failure — `failed`, no retry |
| 403 | Permanent failure — `failed`, no retry |
| 404 | Permanent failure — `failed`, no retry |
| 408 | Retry |
| 429 | Retry with longer delay (respect Retry-After header if present; otherwise use standard backoff) |
| 5xx | Retry |
| Timeout (httpx.TimeoutException) | Retry |
| Network error (httpx.RequestError) | Retry |
| attempt_count >= max_attempts on retry path | `dead_letter` |

Retry delay uses the same exponential backoff formula from Capstone 2:
```python
base_seconds = min(30 * (2 ** (attempt - 1)), 900)
jitter = random.randint(0, 30)
next_attempt_at = now_utc() + timedelta(seconds=base_seconds + jitter)
```

### 3.7 Mock Receiver Update

Update `mock_receiver/app.py` to:
- Extract `X-ReliableFlow-Signature`, `X-ReliableFlow-Timestamp`, and raw body.
- Verify the HMAC signature using a configured test secret.
- Return 200 on valid signature, 400 on invalid signature.
- Log verification result.

The mock receiver's test secret must be set through environment variable, not hardcoded.

### 3.8 Delivery List, Detail, and Attempt History APIs

```
GET /api/v1/webhook-deliveries
GET /api/v1/webhook-deliveries/{delivery_id}
GET /api/v1/webhook-deliveries/{delivery_id}/attempts
```

All filtered by workspace via X-Api-Key dependency. Paginated list with optional status filter. Included if feasible within Capstone 3 scope — if the delivery service alone is too large, these endpoints are the first thing to defer to Capstone 4.

---

## 4. Strict Out-of-Scope Work

The following must NOT be implemented during Capstone 3:

- **Scheduler/cron service** — `scheduled_jobs` table and scheduler loop remain deferred.
- **Dead-letter replay UI or replay endpoints for webhooks** — `POST /api/v1/webhook-deliveries/{delivery_id}/replay` and dead-letter list endpoints are deferred unless the Core Build is significantly ahead of schedule. If deferred, they must be noted in the implementation log.
- **Tenant isolation hardening beyond current X-Api-Key workspace filter** — No role-based access control, no cross-workspace audit enforcement beyond what exists.
- **CI/CD pipeline** — GitHub Actions workflow is deferred to a later capstone.
- **Observability metrics / Prometheus / OpenTelemetry** — Structured JSON logs are already present; no new metrics endpoints or tracing instrumentation.
- **Live Docker E2E test** — Docker Compose and a running stack are not required to pass the Capstone 3 gate unless explicitly added as a documented stretch goal after the Core Build passes.
- **Admin dashboard** — Deferred to a later capstone.
- **Rate limiting** — Deferred.
- **`scheduled_jobs` table migration** — Only the `0003` migration for webhook tables is in scope.

---

## 5. Proposed Schema Fields and Indexes

Based on BUILDING_PLAN.md sections 8.4, 8.7, 8.8, and 8.11. Any deliberate drift from the plan must be documented in the implementation log during Core Build with a reason.

### `webhook_endpoints`

```sql
id               UUID PRIMARY KEY DEFAULT gen_random_uuid()
workspace_id     UUID NOT NULL REFERENCES workspaces(id)
name             TEXT NOT NULL
url              TEXT NOT NULL
secret           TEXT NOT NULL          -- raw HMAC signing secret, never returned after creation
event_types      JSONB NOT NULL         -- array of event type strings
is_active        BOOLEAN NOT NULL DEFAULT true
max_attempts     INT NOT NULL DEFAULT 5
timeout_seconds  INT NOT NULL DEFAULT 10
created_at       TIMESTAMPTZ NOT NULL
updated_at       TIMESTAMPTZ NOT NULL
```

### `webhook_deliveries`

```sql
id               UUID PRIMARY KEY DEFAULT gen_random_uuid()
workspace_id     UUID NOT NULL REFERENCES workspaces(id)
job_id           UUID NOT NULL REFERENCES jobs(id)
endpoint_id      UUID NOT NULL REFERENCES webhook_endpoints(id)
event_type       TEXT NOT NULL
status           TEXT NOT NULL          -- pending/sending/succeeded/failed/dead_letter
payload_json     JSONB NOT NULL
next_attempt_at  TIMESTAMPTZ NOT NULL
attempt_count    INT NOT NULL DEFAULT 0
max_attempts     INT NOT NULL DEFAULT 5
created_at       TIMESTAMPTZ NOT NULL
updated_at       TIMESTAMPTZ NOT NULL
```

### `webhook_delivery_attempts`

```sql
id                     UUID PRIMARY KEY DEFAULT gen_random_uuid()
delivery_id            UUID NOT NULL REFERENCES webhook_deliveries(id)
attempt_number         INT NOT NULL
request_url            TEXT NOT NULL
request_headers_json   JSONB NOT NULL    -- excludes secret values; safe to store
request_body_hash      TEXT NOT NULL     -- SHA-256 hex of raw request body
response_status_code   INT NULL
response_body_preview  TEXT NULL         -- first 500 chars max
error_message          TEXT NULL
latency_ms             INT NULL
created_at             TIMESTAMPTZ NOT NULL
```

### Indexes (from BUILDING_PLAN.md 8.11, reproduced for migration 0003)

```sql
CREATE INDEX idx_webhook_deliveries_ready
ON webhook_deliveries (status, next_attempt_at, created_at);

CREATE INDEX idx_webhook_deliveries_workspace_status
ON webhook_deliveries (workspace_id, status);
```

No index on `webhook_endpoints` beyond the primary key and `workspace_id` FK is planned unless benchmarking shows a need — this is a deliberate minimal drift from the plan.

**Planned Alembic migration:** `0003` — adds `webhook_endpoints`, `webhook_deliveries`, `webhook_delivery_attempts` and the two indexes above. Migration `0002` must remain the only existing head before this work starts.

---

## 6. Tests and Done Criteria

The following tests must pass before Capstone 3 is considered complete. These map to the BUILDING_PLAN.md testing plan (sections 13 and 18).

| # | Test | Type |
|---|---|---|
| 1 | Create webhook endpoint via API; verify response includes raw secret once | Integration |
| 2 | List/detail endpoint does not expose raw secret | Integration |
| 3 | Successful webhook send to mock receiver; delivery status = succeeded | Integration |
| 4 | Mock receiver verifies HMAC signature (valid secret) | Contract |
| 5 | Mock receiver rejects invalid signature (wrong secret) | Contract |
| 6 | 5xx response from receiver causes retry; delivery attempt_count increments | Integration |
| 7 | 400 response from receiver causes permanent failure; no retry | Integration |
| 8 | Delivery attempt history populated for each attempt | Integration |
| 9 | Delivery reaches dead_letter after exhausting max_attempts | Integration |
| 10 | Unit test for HMAC signature generation/verification round-trip | Unit |
| 11 | Unit test for retry classification (all status codes in table) | Unit |
| 12 | Delivery list API returns workspace-scoped deliveries only | Integration |

All network calls in tests must use mocked httpx (`respx` or `unittest.mock`) unless the test is explicitly designated as a live mock receiver test. Live mock receiver tests must be isolated and documented.

Total test count after Capstone 3: target 110+ (80 existing + ~30 new).

---

## 7. Risks and Caveats

**No live DB row-lock proof from Capstone 2.**
Worker correctness is covered by unit tests/mocked AsyncMock sessions; no live DB worker integration, row-lock, or concurrency proof exists yet. A production-grade concurrent load test was not run. Do not claim the worker is proven safe under high concurrency — claim it is tested safe under the scenarios in the test suite.

**Exactly-once delivery must not be claimed.**
Per BUILDING_PLAN.md section 5: ReliableFlow provides retry-safe, idempotent webhook delivery. A delivery can succeed at the receiver before ReliableFlow records the success. Retries after a crash may cause duplicate deliveries at the receiver. The correct professional claim is: "retry-safe, traceable webhook delivery with attempt history and dead-letter recovery."

**Raw webhook secrets must not be logged or stored in docs.**
The `webhook_endpoints.secret` column stores the raw signing secret. This is a deliberate design choice: the secret is a shared signing key, not a user credential, and plaintext storage is intentional to enable HMAC computation. It must still be handled carefully:
- Never appear in application logs (structured or otherwise).
- Never appear in test fixture output or test log lines.
- Never be returned in list/detail API responses (return a masked indicator such as `"secret": "rf_whsec_***"` or omit entirely).
- Be returned in full exactly once: in the `POST /api/v1/webhook-endpoints` creation response.
- Never appear in implementation logs, verification logs, or any committed markdown file.

**Network tests must be deterministic.**
All integration tests for HTTP delivery must mock the outbound HTTP call with `respx` or equivalent. Tests that hit a live mock receiver must be explicitly labeled `@pytest.mark.live` and skipped by default in CI.

**`request_headers_json` in delivery attempts must not include the `X-ReliableFlow-Signature` value in plaintext** if a policy decision is made to exclude it — the raw secret is not in the header but the HMAC is. Storing the HMAC in the attempt record is acceptable (it is a one-way hash and reveals nothing about the secret), but this should be confirmed during implementation review.

**Schema drift from plan must be documented.**
Any field added, removed, renamed, or type-changed relative to BUILDING_PLAN.md sections 8.4, 8.7, 8.8 must be noted in the implementation log with a reason. The plan is the authoritative reference; deviations are allowed but must be explicit.

---

## 8. Gate Checks Before Capstone 3 Lock

All of the following must pass before locking release label/deliverable `v0.4-webhook-delivery` and committing the lock boundary:

```bash
# Lint
make lint
# equivalent: uv run ruff check .

# Tests (all 110+ must pass)
make test
# equivalent: uv run pytest

# Lock file current
uv lock --check

# Single Alembic head at 0003
uv run alembic heads
# expected output: one line ending in "(head)"

# Migration 0003 SQL review (no destructive operations)
uv run alembic upgrade head --sql

# Import checks for webhook modules
uv run python -c "from app.models.webhook import WebhookEndpoint, WebhookDelivery, WebhookDeliveryAttempt"
uv run python -c "from app.schemas.webhook import WebhookEndpointCreate, WebhookEndpointRead, WebhookDeliveryRead, WebhookDeliveryAttemptRead"
uv run python -c "from app.services.webhook_delivery_service import deliver_webhook, classify_response"

# Proof docs accurate
# Implementation log exists at docs/implementation-logs/capstone-3/YYYY-MM-DD-claude-code-core-build.md
# Verification log exists at docs/implementation-logs/capstone-3/YYYY-MM-DD-verifier-core-build.md
```

No lock is accepted with skipped tests, lint errors, multiple Alembic heads, or missing proof docs.

---

**Log type:** Pre-build scope
**Author:** Claude Code (planning/log keeper)
**Next step:** Lead/Integrator assigns Core Build to Claude Code implementer

---

## Fix Iteration 1 — 2026-06-06

Corrections applied based on verifier Raman's findings. No implementation code was written.

Changes made:
1. Removed false claim that git tag `v0.3-worker-retry` exists; now states Capstone 2 is locked at commit `35afc27` with release label `v0.3-worker-retry`.
2. Replaced `job_state_machine.py` reference with `app/services/transitions.py` as canonical transition authority; `app/services/job_status.py` noted as compatibility re-export only.
3. Corrected Capstone 2 test coverage claim: worker correctness is covered by unit/mocked `AsyncMock` tests; no live DB worker integration, row-lock, or concurrency proof exists.
4. Marked `webhook.send` as proposed Capstone 3 implementation work, not currently supported; noted current default handlers are `email.mock_send` and `report.generate` only.
5. Removed requirement for a nonexistent localhost/dev settings flag; URL validation will use existing `reliableflow_env` setting, with any new named flag deferred to Capstone 3 implementation if warranted.
6. Added `POST /api/v1/webhook-endpoints/{endpoint_id}/test` to the endpoint route surface as in-scope, testable with mocked `httpx` via `respx`.
7. Clarified that raw secret storage is a deliberate design choice (shared signing key, not user credential) while maintaining all safety constraints on exposure.

## Fix Iteration 2 — 2026-06-06

Corrections applied based on Lead/Integrator review. No implementation code was written.

Changes made:
1. In Risks and Caveats, "No live DB row-lock proof from Capstone 2": replaced false claim that worker correctness is covered by integration tests against a real test database. Correct statement: worker correctness is covered by unit tests/mocked AsyncMock sessions; no live DB worker integration, row-lock, or concurrency proof exists yet.
2. In Gate Checks Before Capstone 3 Lock: replaced "before tagging v0.4-webhook-delivery" with "before locking release label/deliverable v0.4-webhook-delivery and committing the lock boundary", consistent with this repo's convention of lock commits rather than git tags.
