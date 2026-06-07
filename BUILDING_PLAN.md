# ReliableFlow — Background Jobs & Webhook Delivery Platform Building Plan

## 1. Project Overview

**Project name:** ReliableFlow  
**Project type:** Production-style backend system  
**Main goal:** Build a reliable background job queue and webhook delivery platform that shows backend engineering, API design, PostgreSQL schema design, retry logic, idempotency, observability, Docker, CI/CD, and testing.

### One-Sentence Pitch

ReliableFlow is a backend platform that lets users submit background jobs through an API, process them asynchronously with workers, deliver signed webhooks, retry failures safely, inspect delivery attempts, replay dead-letter jobs, and monitor queue health.

### Why This Project Is Worth Building

This project is stronger than a normal CRUD app because it demonstrates real production backend problems:

- Background job processing
- Worker coordination
- Retry and backoff logic
- Dead-letter queues
- Webhook delivery
- API-key authentication
- Multi-tenant workspace isolation
- Idempotency keys
- PostgreSQL transaction design
- Redis usage
- Docker Compose services
- Health checks
- Structured logging
- Debugging documentation
- Unit, integration, concurrency, and E2E testing
- CI/CD with GitHub Actions

---

## 2. Target Users and Use Cases

### Target Users

| User Type | Need |
|---|---|
| SaaS developer | Needs reliable background processing and webhook delivery |
| Internal tools team | Needs to automate recurring jobs and third-party API calls |
| E-commerce business | Needs reliable order, refund, and inventory event delivery |
| Sales/CRM team | Needs automated lead-sync and outreach workflow triggers |
| Admin/operations user | Needs to inspect failed jobs and replay them safely |

### Example Use Cases

| Use Case | Example Workflow |
|---|---|
| E-commerce event delivery | Order created -> job submitted -> webhook sent to fulfillment system |
| Sales automation | Lead scored -> webhook delivered to CRM -> failed calls retried |
| Reporting automation | Weekly report scheduled -> background worker generates report |
| Email notification | User action creates job -> worker sends email asynchronously |
| Data import | CSV import job submitted -> worker processes import in background |
| Client operations | Client portal creates report-generation or notification jobs |

---

## 3. Recommended Tech Stack

### Backend

| Area | Tool |
|---|---|
| API framework | FastAPI |
| Language | Python 3.13 |
| Data validation | Pydantic v2 |
| Database | PostgreSQL |
| ORM | SQLAlchemy async |
| Migration | Alembic |
| Cache/queue signal | Redis |
| HTTP client | httpx |
| Testing | pytest, pytest-asyncio |
| Linting/formatting | Ruff |
| Package manager | uv |

### Infrastructure

| Area | Tool |
|---|---|
| Local environment | Docker Compose |
| CI/CD | GitHub Actions |
| API documentation | FastAPI OpenAPI/Swagger |
| Optional tracing | OpenTelemetry |
| Optional metrics | Prometheus/Grafana |
| Optional dashboard | React + TypeScript + Vite or Next.js |

### Recommended Repository Name

```text
reliableflow
```

---

## 4. Final Feature Scope

### Core Features

- Workspace/tenant model
- API-key authentication
- Job creation API
- Job status tracking
- Worker service
- Job state machine
- Retry/backoff logic
- Dead-letter queue
- Webhook endpoint registration
- Signed webhook delivery
- Webhook delivery attempt history
- Manual replay for failed jobs and webhooks
- Scheduled recurring jobs
- Structured JSON logs
- Health check endpoints
- Docker Compose local demo
- GitHub Actions CI
- Strong README and demo script

### Optional Polish Features

- Admin dashboard
- OpenTelemetry tracing
- Prometheus metrics
- Rate limiting
- Role-based dashboard users
- Cloud deployment
- Webhook payload schema versioning
- CSV job import demo

---

## 5. Important Product Claim

Do **not** claim true exactly-once webhook delivery.

A safer and more professional claim is:

> ReliableFlow provides retry-safe, idempotent webhook delivery using idempotency keys, database-backed state transitions, delivery attempts, deduplication, and dead-letter recovery.

### Why This Matters

External HTTP calls can fail after the receiver processes the request but before ReliableFlow receives the response. Because of this, the system can make retries safe and traceable, but it should not overclaim mathematically perfect exactly-once delivery.

---

## 6. System Architecture

### High-Level Architecture

```text
Client / API User
      |
      v
FastAPI API Service
      |
      | writes jobs, endpoints, schedules
      v
PostgreSQL  <-----> Redis
      ^
      |
Worker Service
      |
      | sends HTTP webhook
      v
External Webhook Receiver

Scheduler Service
      |
      | creates jobs from due schedules
      v
PostgreSQL

Admin Dashboard / Swagger UI
      |
      v
FastAPI API Service
```

### Service Responsibilities

| Service | Responsibility |
|---|---|
| `api` | Accept job requests, manage webhook endpoints, expose job/delivery status |
| `worker` | Claim jobs, process jobs, send webhooks, retry failures |
| `scheduler` | Create jobs from recurring schedules |
| `postgres` | Main source of truth for jobs, attempts, tenants, endpoints, schedules |
| `redis` | Optional queue signal, rate limiting, temporary locks, cache |
| `mock-receiver` | Local webhook target for development and testing |
| `admin-ui` | Optional dashboard for queue health, jobs, deliveries, and dead-letter replay |

---

## 7. Repository Structure

```text
reliableflow/
  app/
    api/
      routes/
      dependencies.py
      errors.py
    core/
      config.py
      security.py
      time.py
      logging.py
    db/
      session.py
      base.py
    models/
      workspace.py
      user.py
      api_key.py
      job.py
      webhook.py
      schedule.py
      audit.py
    schemas/
      job.py
      webhook.py
      schedule.py
      auth.py
      metrics.py
    services/
      job_service.py
      webhook_service.py
      retry_service.py
      idempotency_service.py
      schedule_service.py
      audit_service.py
      metrics_service.py
    workers/
      main.py
      job_runner.py
      job_handlers.py
      lock_recovery.py
    scheduler/
      main.py
      cron.py
    observability/
      request_id.py
      metrics.py
      tracing.py
    main.py
  tests/
    unit/
    integration/
    e2e/
    concurrency/
    fixtures/
  mock_receiver/
    app.py
    Dockerfile
  alembic/
    versions/
  docs/
    architecture.md
    api_examples.md
    debugging/
      duplicate_webhook_delivery.md
      stuck_job_recovery.md
      tenant_isolation_bug.md
  scripts/
    seed.py
    create_api_key.py
  docker/
  docker-compose.yml
  Dockerfile
  pyproject.toml
  alembic.ini
  Makefile
  .env.example
  README.md
```

---

## 8. Database Design

### 8.1 `workspaces`

Represents a tenant/company.

```text
id UUID PRIMARY KEY
name TEXT NOT NULL
slug TEXT UNIQUE NOT NULL
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

### 8.2 `users`

Optional for dashboard login.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
email TEXT UNIQUE NOT NULL
password_hash TEXT NOT NULL
role TEXT NOT NULL -- owner/admin/developer/viewer
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

### 8.3 `api_keys`

Used by external systems to submit jobs.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
name TEXT NOT NULL
key_hash TEXT NOT NULL
prefix TEXT NOT NULL
last_used_at TIMESTAMPTZ NULL
revoked_at TIMESTAMPTZ NULL
created_at TIMESTAMPTZ NOT NULL
```

Important rule:

```text
Never store raw API keys.
Store only the hash.
Show the raw key once when it is created.
```

### 8.4 `webhook_endpoints`

Registered delivery URLs.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
name TEXT NOT NULL
url TEXT NOT NULL
secret TEXT NOT NULL
event_types JSONB NOT NULL
is_active BOOLEAN NOT NULL DEFAULT true
max_attempts INT NOT NULL DEFAULT 5
timeout_seconds INT NOT NULL DEFAULT 10
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

### 8.5 `jobs`

Main background job table.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
job_type TEXT NOT NULL
status TEXT NOT NULL -- pending/running/succeeded/failed/canceled/dead_letter
priority INT NOT NULL DEFAULT 0
payload_json JSONB NOT NULL
result_json JSONB NULL
idempotency_key TEXT NULL
dedupe_hash TEXT NULL
run_after TIMESTAMPTZ NOT NULL
attempt_count INT NOT NULL DEFAULT 0
max_attempts INT NOT NULL DEFAULT 5
locked_by TEXT NULL
locked_until TIMESTAMPTZ NULL
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

### 8.6 `job_attempts`

Stores each processing attempt.

```text
id UUID PRIMARY KEY
job_id UUID REFERENCES jobs(id)
worker_id TEXT NOT NULL
attempt_number INT NOT NULL
status TEXT NOT NULL
started_at TIMESTAMPTZ NOT NULL
finished_at TIMESTAMPTZ NULL
error_type TEXT NULL
error_message TEXT NULL
duration_ms INT NULL
```

### 8.7 `webhook_deliveries`

Represents one webhook event sent to one endpoint.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
job_id UUID REFERENCES jobs(id)
endpoint_id UUID REFERENCES webhook_endpoints(id)
event_type TEXT NOT NULL
status TEXT NOT NULL -- pending/sending/succeeded/failed/dead_letter
payload_json JSONB NOT NULL
next_attempt_at TIMESTAMPTZ NOT NULL
attempt_count INT NOT NULL DEFAULT 0
max_attempts INT NOT NULL DEFAULT 5
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

### 8.8 `webhook_delivery_attempts`

Stores each HTTP delivery attempt.

```text
id UUID PRIMARY KEY
delivery_id UUID REFERENCES webhook_deliveries(id)
attempt_number INT NOT NULL
request_url TEXT NOT NULL
request_headers_json JSONB NOT NULL
request_body_hash TEXT NOT NULL
response_status_code INT NULL
response_body_preview TEXT NULL
error_message TEXT NULL
latency_ms INT NULL
created_at TIMESTAMPTZ NOT NULL
```

### 8.9 `scheduled_jobs`

Stores recurring jobs.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
name TEXT NOT NULL
job_type TEXT NOT NULL
cron_expression TEXT NOT NULL
payload_template_json JSONB NOT NULL
is_active BOOLEAN NOT NULL DEFAULT true
last_run_at TIMESTAMPTZ NULL
next_run_at TIMESTAMPTZ NOT NULL
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

### 8.10 `audit_events`

Tracks important user/system actions.

```text
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
actor_type TEXT NOT NULL -- user/api_key/system
actor_id UUID NULL
event_type TEXT NOT NULL
entity_type TEXT NOT NULL
entity_id UUID NOT NULL
metadata_json JSONB NULL
created_at TIMESTAMPTZ NOT NULL
```

### 8.11 Recommended Indexes

```sql
CREATE INDEX idx_jobs_ready
ON jobs (status, run_after, priority, created_at);

CREATE INDEX idx_jobs_workspace_status
ON jobs (workspace_id, status);

CREATE UNIQUE INDEX idx_jobs_idempotency
ON jobs (workspace_id, idempotency_key)
WHERE idempotency_key IS NOT NULL;

CREATE INDEX idx_webhook_deliveries_ready
ON webhook_deliveries (status, next_attempt_at, created_at);

CREATE INDEX idx_webhook_deliveries_workspace_status
ON webhook_deliveries (workspace_id, status);

CREATE INDEX idx_scheduled_jobs_due
ON scheduled_jobs (is_active, next_run_at);
```

---

## 9. API Design

### 9.1 Authentication

Support API-key authentication for external systems.

```http
Authorization: Bearer rf_live_xxxxx
```

Optional dashboard authentication can be added later with JWT/session login.

---

### 9.2 Health Endpoints

```http
GET /health/live
GET /health/ready
```

Readiness should check:

- API process is running
- PostgreSQL connection works
- Redis connection works
- Alembic migration version is current

---

### 9.3 Job Endpoints

```http
POST /api/v1/jobs
GET /api/v1/jobs
GET /api/v1/jobs/{job_id}
POST /api/v1/jobs/{job_id}/cancel
POST /api/v1/jobs/{job_id}/retry
GET /api/v1/jobs/{job_id}/attempts
```

#### Example Create Job Request

```json
{
  "job_type": "webhook.send",
  "priority": 5,
  "payload": {
    "event": "order.created",
    "order_id": "ord_123",
    "customer_email": "customer@example.com"
  },
  "run_after": "2026-06-06T10:00:00Z",
  "max_attempts": 5
}
```

#### Example Create Job Response

```json
{
  "job_id": "job_123",
  "status": "pending",
  "created_at": "2026-06-06T10:00:00Z",
  "idempotent_replay": false
}
```

---

### 9.4 Webhook Endpoint APIs

```http
POST /api/v1/webhook-endpoints
GET /api/v1/webhook-endpoints
GET /api/v1/webhook-endpoints/{endpoint_id}
PATCH /api/v1/webhook-endpoints/{endpoint_id}
DELETE /api/v1/webhook-endpoints/{endpoint_id}
POST /api/v1/webhook-endpoints/{endpoint_id}/test
```

#### Example Create Webhook Endpoint Request

```json
{
  "name": "Fulfillment System",
  "url": "https://example.com/webhooks/reliableflow",
  "event_types": ["job.succeeded", "job.failed"],
  "max_attempts": 5,
  "timeout_seconds": 10
}
```

---

### 9.5 Webhook Delivery APIs

```http
GET /api/v1/webhook-deliveries
GET /api/v1/webhook-deliveries/{delivery_id}
GET /api/v1/webhook-deliveries/{delivery_id}/attempts
POST /api/v1/webhook-deliveries/{delivery_id}/replay
```

---

### 9.6 Dead-Letter Queue APIs

```http
GET /api/v1/dead-letter/jobs
GET /api/v1/dead-letter/webhooks
POST /api/v1/dead-letter/jobs/{job_id}/replay
POST /api/v1/dead-letter/webhooks/{delivery_id}/replay
```

---

### 9.7 Scheduled Job APIs

```http
POST /api/v1/schedules
GET /api/v1/schedules
GET /api/v1/schedules/{schedule_id}
PATCH /api/v1/schedules/{schedule_id}
DELETE /api/v1/schedules/{schedule_id}
```

#### Example Schedule Request

```json
{
  "name": "Daily failed webhook summary",
  "job_type": "report.generate",
  "cron_expression": "0 9 * * *",
  "payload_template": {
    "report_type": "failed_webhooks",
    "send_to": "admin@example.com"
  }
}
```

---

### 9.8 Metrics Summary API

```http
GET /api/v1/metrics/summary
```

#### Example Response

```json
{
  "jobs": {
    "pending": 42,
    "running": 3,
    "succeeded_24h": 1209,
    "failed_24h": 17,
    "dead_letter": 5
  },
  "webhooks": {
    "pending": 10,
    "succeeded_24h": 832,
    "failed_24h": 21,
    "average_latency_ms": 184
  }
}
```

---

## 10. Job State Machine

### Job Statuses

```text
pending
running
succeeded
failed
dead_letter
canceled
```

### Valid Transitions

```text
pending -> running
running -> succeeded
running -> failed
failed -> pending
failed -> dead_letter
pending -> canceled
failed -> canceled
dead_letter -> pending
```

### Invalid Transitions

```text
succeeded -> running
canceled -> running
dead_letter -> succeeded
succeeded -> pending
canceled -> pending
```

### Implementation Rule

Put all transitions inside one service:

```text
app/services/job_state_machine.py
```

Do not allow random route/worker code to directly change job status.

### Definition of Done

- Valid transitions are tested.
- Invalid transitions raise domain errors.
- Worker uses the state machine.
- API retry/cancel endpoints use the state machine.
- Dead-letter replay uses the state machine.

---

## 11. Retry and Backoff Logic

### Retry Rules

| Attempt | Delay |
|---:|---|
| 1 | 30 seconds |
| 2 | 2 minutes |
| 3 | 5 minutes |
| 4 | 15 minutes |
| 5 | Move to dead-letter |

### Retry Formula

```python
def calculate_next_retry(attempt: int) -> datetime:
    base_seconds = min(30 * (2 ** (attempt - 1)), 900)
    jitter = random.randint(0, 30)
    return now_utc() + timedelta(seconds=base_seconds + jitter)
```

### Testing Rule

For tests, inject a fake clock and fake random jitter so retry timing is deterministic.

---

## 12. Worker Service Design

### Worker Responsibilities

1. Poll for ready jobs.
2. Claim one job safely.
3. Mark it `running`.
4. Execute job logic.
5. Store result or error.
6. Retry if needed.
7. Move job to dead-letter if max attempts reached.
8. Write attempt history.
9. Release or recover locks.
10. Log every important step.

### Job Claiming Query

```sql
SELECT id
FROM jobs
WHERE status = 'pending'
  AND run_after <= now()
ORDER BY priority DESC, created_at ASC
FOR UPDATE SKIP LOCKED
LIMIT 1;
```

### Claim Update

```sql
UPDATE jobs
SET status = 'running',
    locked_by = :worker_id,
    locked_until = :locked_until,
    attempt_count = attempt_count + 1,
    updated_at = now()
WHERE id = :job_id;
```

### Supported Job Types

| Job Type | Purpose |
|---|---|
| `webhook.send` | Sends webhook events to registered endpoints |
| `email.mock_send` | Simulates sending email |
| `report.generate` | Generates a JSON report |
| `csv.import_mock` | Simulates CSV import processing |
| `http.request` | Calls a configured external API |

### Stuck Job Recovery

If a worker crashes, a job may stay `running`. Add recovery logic:

```text
If status = running and locked_until < now():
    set status = pending
    clear locked_by
    clear locked_until
    write audit event
```

### Graceful Shutdown

When worker receives shutdown signal:

```text
1. Stop claiming new jobs.
2. Finish current job if possible.
3. Log shutdown event.
4. Let lock recovery handle unfinished jobs.
```

### Definition of Done

- Two workers can run at the same time.
- A job is not normally processed by both workers.
- Expired locks are recovered.
- Worker logs include worker ID, job ID, attempt number, status, and duration.

---

## 13. Webhook Delivery Design

### Delivery Flow

```text
Job succeeds
   ↓
Create webhook_delivery rows
   ↓
Worker sends HTTP POST
   ↓
Receiver returns response or request fails
   ↓
Record webhook_delivery_attempt
   ↓
Mark succeeded, retry, or dead_letter
```

### Webhook Request Headers

```http
POST https://client-app.com/webhooks/reliableflow
Content-Type: application/json
X-ReliableFlow-Event: job.succeeded
X-ReliableFlow-Delivery-Id: <uuid>
X-ReliableFlow-Timestamp: <unix_timestamp>
X-ReliableFlow-Signature: sha256=<hmac>
```

### Signature Logic

Use HMAC SHA-256.

```text
signature_payload = timestamp + "." + raw_body
signature = HMAC_SHA256(endpoint_secret, signature_payload)
```

### Retry Decision Table

| Result | Behavior |
|---|---|
| HTTP 200-299 | Mark succeeded |
| HTTP 400 | Permanent failure |
| HTTP 401/403 | Permanent failure |
| HTTP 404 | Permanent failure |
| HTTP 408 | Retry |
| HTTP 429 | Retry with longer delay |
| HTTP 500-599 | Retry |
| Timeout | Retry |
| Network error | Retry |

### Delivery Attempt Data

Store the following for every attempt:

- Endpoint URL
- Status code
- Error message
- Latency
- Response preview
- Request body hash
- Attempt number
- Created timestamp

### Definition of Done

- Every webhook delivery has full attempt history.
- Failed webhooks retry automatically.
- Permanent failures do not retry forever.
- Dead-letter webhooks can be replayed manually.
- Mock receiver can verify signatures.

---

## 14. Idempotency and Deduplication

### Why This Matters

If a client submits the same request twice because of a timeout, ReliableFlow should not create duplicate work.

### API Header

```http
Idempotency-Key: order_123_created
```

### Example Request

```json
{
  "job_type": "webhook.send",
  "payload": {
    "event": "order.created",
    "order_id": "123"
  }
}
```

### Duplicate Behavior

If the same workspace sends the same key again:

- Return the original job.
- Do not create a duplicate job.
- Include `idempotent_replay: true` in the response.

### Example Duplicate Response

```json
{
  "job_id": "same-as-before",
  "status": "pending",
  "idempotent_replay": true
}
```

### Database Rule

```sql
CREATE UNIQUE INDEX idx_jobs_idempotency
ON jobs (workspace_id, idempotency_key)
WHERE idempotency_key IS NOT NULL;
```

### Definition of Done

- Duplicate requests with the same idempotency key return the same job.
- Duplicate requests without an idempotency key create separate jobs.
- Concurrent duplicate requests are tested.

---

## 15. Scheduler Service

### Purpose

Add recurring jobs to show production backend depth.

### Example Scheduled Jobs

| Schedule | Job |
|---|---|
| Every day at 9 AM | Generate failed webhook summary |
| Every hour | Retry stale import records |
| Every Monday | Generate weekly client report |
| Every night | Run cleanup job |

### Scheduler Flow

```text
1. Find schedules where is_active = true and next_run_at <= now().
2. Create a job from payload_template_json.
3. Use schedule_id + scheduled_run_time as idempotency key.
4. Update last_run_at.
5. Compute next_run_at.
6. Write audit event.
```

### Anti-Duplicate Rule

```text
idempotency_key = schedule_id + ':' + scheduled_run_time
```

### Definition of Done

- Scheduler creates jobs at correct times.
- Scheduler does not duplicate jobs after restart.
- Scheduled jobs appear in the same job list as API-created jobs.
- Scheduler has integration tests.

---

## 16. Tenant Isolation and Security

### Tenant Rule

Every major table should include:

```text
workspace_id
```

Every query must filter by workspace.

### API Key Creation Flow

```text
1. User creates API key.
2. System generates raw key.
3. System stores only key hash.
4. System shows raw key once.
5. API requests use Authorization: Bearer <key>.
```

### Roles for Optional Dashboard

| Role | Permission |
|---|---|
| owner | Full access |
| admin | Manage jobs and endpoints |
| developer | Create jobs and view jobs |
| viewer | Read-only access |

### Security Checklist

- [ ] Hash API keys.
- [ ] Never log raw secrets.
- [ ] Hide webhook secrets after creation.
- [ ] Validate webhook URLs.
- [ ] Block localhost/internal IPs in production mode.
- [ ] Add request size limits.
- [ ] Add rate limits per workspace.
- [ ] Add audit logs for replay/delete/update actions.
- [ ] Make every query workspace-scoped.
- [ ] Add tenant isolation tests.

---

## 17. Observability, Logs, and Debugging

### Structured Log Example

```json
{
  "level": "info",
  "message": "webhook_delivery_attempt_finished",
  "request_id": "req_123",
  "workspace_id": "ws_456",
  "job_id": "job_789",
  "delivery_id": "del_111",
  "attempt": 2,
  "status_code": 500,
  "latency_ms": 203,
  "will_retry": true
}
```

### Request ID

Every API request should receive or generate:

```text
X-Request-Id
```

Propagate request ID to:

- API response headers
- job row
- job attempt
- webhook delivery attempt
- logs

### Metrics to Track

| Metric | Purpose |
|---|---|
| pending jobs | Queue depth |
| running jobs | Active work |
| succeeded jobs | Throughput |
| failed jobs | Failure trend |
| dead-letter count | Serious unresolved failures |
| average job duration | Performance |
| webhook success rate | Delivery reliability |
| webhook latency | External endpoint performance |
| retry count | Instability indicator |

### Debugging Writeups

Create these files:

```text
docs/debugging/duplicate_webhook_delivery.md
docs/debugging/stuck_job_recovery.md
docs/debugging/tenant_isolation_bug.md
```

Each writeup should use this format:

```md
# Bug Title

## Symptom
What happened?

## Root Cause
Why did it happen?

## Fix
What code change fixed it?

## Test Added
What test prevents regression?
```

---

## 18. Testing Plan

### Testing Goal

ReliableFlow should prove that you can test real backend behavior, not just simple functions.

### Unit Tests

```text
test_job_status_transitions.py
test_retry_backoff.py
test_hmac_signature.py
test_idempotency_key_hash.py
test_cron_next_run.py
test_url_validation.py
```

### Integration Tests

```text
test_create_job_api.py
test_job_idempotency_api.py
test_worker_claims_job.py
test_worker_retries_failed_job.py
test_webhook_delivery_success.py
test_webhook_delivery_failure.py
test_dead_letter_replay.py
test_tenant_isolation.py
```

### Concurrency Tests

```text
test_two_workers_do_not_process_same_job.py
test_duplicate_idempotency_requests_return_same_job.py
test_expired_lock_recovery_requeues_job.py
```

### Contract Tests

```text
test_webhook_headers_match_contract.py
test_webhook_signature_can_be_verified.py
test_webhook_payload_schema_is_stable.py
```

### E2E Test Flow

```text
1. Create workspace.
2. Create API key.
3. Register webhook endpoint.
4. Submit job.
5. Worker processes job.
6. Webhook receiver receives signed payload.
7. API shows succeeded delivery.
8. Delivery attempt history is visible.
```

### Testing Target

| Test Type | Target Count |
|---|---:|
| Unit tests | 25+ |
| Integration tests | 20+ |
| E2E tests | 3+ |
| Concurrency tests | 3+ |
| Total | 50+ meaningful tests |

---

## 19. Docker Compose Plan

### Services

```yaml
services:
  api:
    build: .
    command: uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
    env_file: .env
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis

  worker:
    build: .
    command: uv run python -m app.workers.main
    env_file: .env
    depends_on:
      - postgres
      - redis

  scheduler:
    build: .
    command: uv run python -m app.scheduler.main
    env_file: .env
    depends_on:
      - postgres
      - redis

  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: reliableflow
      POSTGRES_USER: reliableflow
      POSTGRES_PASSWORD: reliableflow
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    ports:
      - "6379:6379"

  mock-receiver:
    build: ./mock_receiver
    ports:
      - "9000:9000"

volumes:
  postgres_data:
```

### Definition of Done

- [ ] `docker compose up --build` starts the API, worker, scheduler, PostgreSQL, Redis, and mock receiver.
- [ ] Swagger docs are available at `http://localhost:8000/docs`.
- [ ] Worker can process a seeded job.
- [ ] Mock receiver receives a signed webhook.
- [ ] Logs are visible through `docker compose logs -f worker`.

---

## 20. Local Developer Commands

Add these commands to a `Makefile` or `justfile`.

```bash
make dev
make test
make lint
make format
make migrate
make seed
make worker
make scheduler
make compose-up
make compose-down
make logs
```

### Example Makefile

```makefile
.PHONY: dev test lint format migrate seed compose-up compose-down worker scheduler logs

dev:
	uv run uvicorn app.main:app --reload

test:
	uv run pytest

lint:
	uv run ruff check .

format:
	uv run ruff format .

migrate:
	uv run alembic upgrade head

seed:
	uv run python scripts/seed.py

worker:
	uv run python -m app.workers.main

scheduler:
	uv run python -m app.scheduler.main

compose-up:
	docker compose up --build

compose-down:
	docker compose down

logs:
	docker compose logs -f api worker scheduler
```

---

## 21. GitHub Actions CI/CD

### CI Pipeline

Create:

```text
.github/workflows/ci.yml
```

Pipeline steps:

```text
1. Checkout repository.
2. Install uv.
3. Install dependencies.
4. Run Ruff lint.
5. Run format check.
6. Start PostgreSQL and Redis test services.
7. Run Alembic migrations.
8. Run pytest.
9. Build Docker image.
```

### Example CI Workflow Skeleton

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_DB: reliableflow_test
          POSTGRES_USER: reliableflow
          POSTGRES_PASSWORD: reliableflow
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

      redis:
        image: redis:7
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v5

      - name: Install Python
        run: uv python install 3.13

      - name: Install dependencies
        run: uv sync --all-extras --dev

      - name: Lint
        run: uv run ruff check .

      - name: Format check
        run: uv run ruff format --check .

      - name: Run migrations
        run: uv run alembic upgrade head
        env:
          DATABASE_URL: postgresql+asyncpg://reliableflow:reliableflow@localhost:5432/reliableflow_test
          REDIS_URL: redis://localhost:6379/0

      - name: Run tests
        run: uv run pytest
        env:
          DATABASE_URL: postgresql+asyncpg://reliableflow:reliableflow@localhost:5432/reliableflow_test
          REDIS_URL: redis://localhost:6379/0

      - name: Build Docker image
        run: docker build -t reliableflow:ci .
```

---

## 22. Optional Admin Dashboard

The dashboard is optional, but it makes the project easier to understand in interviews.

### Recommended Dashboard Stack

- React + TypeScript + Vite
- Tailwind or Material UI
- TanStack Query
- Playwright smoke tests

### Dashboard Pages

| Page | Features |
|---|---|
| Queue Overview | Pending/running/succeeded/failed/dead-letter counts |
| Jobs | List, filter, status, created time, priority |
| Job Detail | Payload, result, attempts, logs |
| Webhook Endpoints | Create, edit, deactivate, test endpoint |
| Deliveries | Status, attempt history, response codes |
| Dead Letter | Inspect and replay failed jobs/webhooks |
| Schedules | Create/edit recurring jobs |

### Minimum Dashboard Scope

If time is limited, only build:

- Queue overview page
- Jobs list page
- Job detail page
- Dead-letter replay button

---

## 23. Build Phases

## Phase 1 — Foundation Setup

### Goal

Create a clean, runnable backend repo.

### Tasks

- [ ] Create project structure.
- [ ] Configure FastAPI app.
- [ ] Configure SQLAlchemy async session.
- [ ] Configure Alembic.
- [ ] Configure PostgreSQL Docker service.
- [ ] Configure Redis Docker service.
- [ ] Add `.env.example`.
- [ ] Add health endpoints.
- [ ] Add Ruff and pytest.
- [ ] Add Makefile commands.

### Definition of Done

- [ ] `make dev` starts API.
- [ ] `make test` runs tests.
- [ ] `make migrate` runs migrations.
- [ ] `/health/live` and `/health/ready` work.

---

## Phase 2 — Workspace and API-Key Auth

### Goal

Add basic tenant model and secure API access.

### Tasks

- [ ] Create `workspaces` table.
- [ ] Create `api_keys` table.
- [ ] Implement API key generation.
- [ ] Store only hashed API keys.
- [ ] Implement API key auth dependency.
- [ ] Add workspace-scoped request context.
- [ ] Add tests for valid/invalid/revoked API keys.

### Definition of Done

- [ ] API requests require valid API key.
- [ ] Workspace ID is available inside routes/services.
- [ ] Raw API key is never stored.

---

## Phase 3 — Job API and State Machine

### Goal

Allow users to create and inspect jobs.

### Tasks

- [ ] Create `jobs` table.
- [ ] Create `job_attempts` table.
- [ ] Add job creation endpoint.
- [ ] Add job list/detail endpoints.
- [ ] Add job cancel endpoint.
- [ ] Add job retry endpoint.
- [ ] Implement state transition service.
- [ ] Add unit tests for valid/invalid transitions.

### Definition of Done

- [ ] Users can create jobs.
- [ ] Users can list jobs by status.
- [ ] State transitions are centralized.
- [ ] Invalid transitions are rejected.

---

## Phase 4 — Worker Processing

### Goal

Process jobs asynchronously.

### Tasks

- [ ] Implement worker loop.
- [ ] Implement job claiming with PostgreSQL locking.
- [ ] Implement job handlers.
- [ ] Implement attempt history.
- [ ] Implement retry/backoff.
- [ ] Implement dead-letter transition.
- [ ] Implement stuck job recovery.
- [ ] Add integration tests for worker success/failure.

### Definition of Done

- [ ] Worker processes pending jobs.
- [ ] Failed jobs retry.
- [ ] Max-attempt failures move to dead-letter.
- [ ] Stuck jobs are recovered.

---

## Phase 5 — Webhook Endpoint Management

### Goal

Allow users to register webhook endpoints.

### Tasks

- [ ] Create `webhook_endpoints` table.
- [ ] Add create/list/detail/update/delete APIs.
- [ ] Add endpoint test API.
- [ ] Store endpoint secret.
- [ ] Validate URLs.
- [ ] Add endpoint tests.

### Definition of Done

- [ ] Users can register webhook endpoints.
- [ ] Users can test endpoint delivery.
- [ ] Invalid URLs are rejected.

---

## Phase 6 — Signed Webhook Delivery

### Goal

Send reliable, signed webhooks.

### Tasks

- [ ] Create `webhook_deliveries` table.
- [ ] Create `webhook_delivery_attempts` table.
- [ ] Implement HMAC signature generation.
- [ ] Implement webhook sender with httpx.
- [ ] Record every delivery attempt.
- [ ] Implement retryable/permanent failure rules.
- [ ] Implement webhook replay endpoint.
- [ ] Add mock receiver service.
- [ ] Add contract tests.

### Definition of Done

- [ ] Webhook deliveries are signed.
- [ ] Mock receiver verifies signature.
- [ ] Failed deliveries retry.
- [ ] Delivery attempts are visible through API.

---

## Phase 7 — Idempotency

### Goal

Prevent duplicate work from repeated API calls.

### Tasks

- [ ] Add `idempotency_key` support.
- [ ] Add unique database index.
- [ ] Read `Idempotency-Key` header.
- [ ] Return existing job on duplicate request.
- [ ] Add concurrency tests.

### Definition of Done

- [ ] Same workspace + same idempotency key returns same job.
- [ ] Concurrent duplicate requests do not create duplicate jobs.

---

## Phase 8 — Scheduler Service

### Goal

Support recurring background jobs.

### Tasks

- [ ] Create `scheduled_jobs` table.
- [ ] Add schedule CRUD APIs.
- [ ] Implement cron parsing.
- [ ] Implement scheduler loop.
- [ ] Use idempotency key for scheduled execution.
- [ ] Add scheduler tests.

### Definition of Done

- [ ] Due schedules create jobs.
- [ ] Scheduler restart does not duplicate jobs.
- [ ] Scheduled jobs appear in normal job list.

---

## Phase 9 — Observability and Debugging Docs

### Goal

Make the project look production-ready.

### Tasks

- [ ] Add request ID middleware.
- [ ] Add structured JSON logs.
- [ ] Add metrics summary endpoint.
- [ ] Add job/delivery IDs to logs.
- [ ] Add audit events.
- [ ] Write 3 debugging docs.

### Definition of Done

- [ ] Logs can trace API request -> job -> worker -> webhook delivery.
- [ ] Metrics summary endpoint works.
- [ ] Debugging docs are committed.

---

## Phase 10 — Docker, CI, and Portfolio Polish

### Goal

Make the project resume-ready.

### Tasks

- [ ] Finalize Dockerfile.
- [ ] Finalize Docker Compose.
- [ ] Add GitHub Actions CI.
- [ ] Add README badges.
- [ ] Add architecture diagram.
- [ ] Add API examples.
- [ ] Add demo script.
- [ ] Add screenshots or terminal GIFs.
- [ ] Add final resume bullets.

### Definition of Done

- [ ] One command starts the whole system.
- [ ] CI passes.
- [ ] README is clear.
- [ ] Project can be demoed in 5 minutes.

---

## 24. GitHub Issue Board

### Foundation

```text
[ ] Refactor project structure into app/api, app/services, app/workers
[ ] Add .env.example and settings module
[ ] Add Docker Compose for API, worker, scheduler, Postgres, Redis
[ ] Add health endpoints
[ ] Add seed script
```

### Database

```text
[ ] Create workspace/user/api_key models
[ ] Create job and job_attempt models
[ ] Create webhook_endpoint and webhook_delivery models
[ ] Create scheduled_job model
[ ] Create audit_event model
[ ] Add Alembic migrations
[ ] Add indexes and unique idempotency constraint
```

### API

```text
[ ] Add API key authentication
[ ] Add job creation endpoint
[ ] Add job list/detail endpoints
[ ] Add job cancel/retry endpoints
[ ] Add webhook endpoint CRUD
[ ] Add webhook test endpoint
[ ] Add delivery list/detail endpoints
[ ] Add dead-letter replay endpoints
[ ] Add schedule CRUD endpoints
```

### Worker

```text
[ ] Implement job claiming with row locking
[ ] Implement job state machine
[ ] Implement retry/backoff service
[ ] Implement dead-letter transition
[ ] Implement stuck job recovery
[ ] Add graceful shutdown
```

### Webhooks

```text
[ ] Implement signed webhook payloads
[ ] Implement delivery attempts
[ ] Implement retryable vs permanent failure logic
[ ] Implement mock receiver
[ ] Implement replay delivery
[ ] Add webhook contract tests
```

### Scheduler

```text
[ ] Implement recurring scheduled jobs
[ ] Compute next run time
[ ] Prevent duplicate scheduled executions
[ ] Add scheduler integration tests
```

### Observability

```text
[ ] Add JSON structured logs
[ ] Add request IDs
[ ] Add job IDs to logs
[ ] Add metrics summary endpoint
[ ] Add OpenTelemetry tracing
[ ] Add debugging writeups
```

### Testing

```text
[ ] Add unit tests for state transitions
[ ] Add unit tests for retry logic
[ ] Add unit tests for HMAC signatures
[ ] Add integration tests for job API
[ ] Add integration tests for worker processing
[ ] Add concurrency tests for two workers
[ ] Add E2E test for full webhook flow
```

### CI/CD

```text
[ ] Add GitHub Actions lint workflow
[ ] Add GitHub Actions test workflow
[ ] Add Docker build workflow
[ ] Add migration smoke test
[ ] Add README badge
```

---

## 25. README Template

Use this structure for the final repository README.

```md
# ReliableFlow

ReliableFlow is a backend platform for reliable background jobs and webhook delivery.

## Problem
Modern applications often need work to happen outside the request/response flow: sending webhooks, processing imports, generating reports, retrying failed API calls, and running scheduled jobs.

## Features
- API-key authentication
- Multi-tenant workspaces
- Background job queue
- Worker service
- Retry/backoff logic
- Dead-letter queue
- Signed webhook delivery
- Webhook delivery attempt history
- Scheduled jobs
- Idempotency keys
- Structured logs
- Health checks
- Docker Compose
- GitHub Actions CI
- Unit, integration, concurrency, and E2E tests

## Architecture
Include diagram here.

## Tech Stack
Python, FastAPI, PostgreSQL, Redis, SQLAlchemy, Alembic, Docker Compose, pytest, Ruff, GitHub Actions.

## Local Setup
Commands here.

## Demo Flow
Step-by-step demo here.

## API Docs
Swagger/OpenAPI link here.

## Testing
Explain test categories and how to run them.

## Debugging Notes
Link to debugging docs.

## Production Considerations
Secrets, health checks, logs, retries, scaling workers, idempotency, tenant isolation.

## Future Improvements
Dashboard, OpenTelemetry, Prometheus/Grafana, cloud deployment, rate limits.
```

---

## 26. Demo Script

Use this in the README or portfolio page.

```bash
# 1. Start all services
make compose-up

# 2. Run migrations
make migrate

# 3. Seed demo data
make seed

# 4. Create webhook endpoint
curl -X POST http://localhost:8000/api/v1/webhook-endpoints \
  -H "Authorization: Bearer rf_live_demo" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Local Mock Receiver",
    "url": "http://mock-receiver:9000/webhooks/reliableflow",
    "event_types": ["job.succeeded", "job.failed"],
    "max_attempts": 5,
    "timeout_seconds": 10
  }'

# 5. Create job
curl -X POST http://localhost:8000/api/v1/jobs \
  -H "Authorization: Bearer rf_live_demo" \
  -H "Idempotency-Key: demo_order_123" \
  -H "Content-Type: application/json" \
  -d '{
    "job_type": "webhook.send",
    "priority": 5,
    "payload": {
      "event": "order.created",
      "order_id": "ord_123"
    }
  }'

# 6. Watch worker logs
docker compose logs -f worker

# 7. View webhook deliveries
curl http://localhost:8000/api/v1/webhook-deliveries \
  -H "Authorization: Bearer rf_live_demo"
```

---

## 27. Final Resume Bullets

Use these after the project is complete.

```text
ReliableFlow — Python, FastAPI, PostgreSQL, Redis, Docker, pytest, GitHub Actions
• Built a production-style background job and webhook delivery platform with API-key authentication, tenant isolation, idempotency keys, retry/backoff logic, scheduled jobs, and dead-letter replay workflows.
• Implemented database-backed worker coordination using PostgreSQL row locking, delivery attempt history, signed webhook payloads, structured JSON logs, health checks, and Docker Compose services for API, worker, scheduler, PostgreSQL, Redis, and mock receiver.
• Added 50+ unit, integration, concurrency, and E2E tests covering job state transitions, duplicate request handling, worker retries, webhook failures, tenant isolation, and replay behavior, with CI checks through GitHub Actions.
```

---

## 28. Short Portfolio Description

```text
ReliableFlow is a backend platform for reliable background jobs and webhook delivery. It lets users submit jobs through an API, process them asynchronously with workers, retry failed webhooks, inspect delivery attempts, replay dead-letter jobs, and monitor queue health. The project emphasizes production backend practices including PostgreSQL-backed state management, idempotency, API-key authentication, Docker Compose, structured logging, and automated tests.
```

---

## 29. Strongest Version to Build

The strongest portfolio version is:

```text
FastAPI + PostgreSQL + Redis + Docker Compose + pytest + GitHub Actions
with:
- API-key auth
- tenant isolation
- job queue
- worker service
- scheduler service
- signed webhooks
- retry/backoff
- dead-letter replay
- structured logs
- health checks
- 50+ tests
- polished README
```

This version will look like a real backend system, not a simple school project or CRUD demo.

---

## 30. Practical Build Priority

Build in this exact order:

1. **Core job API**
2. **Worker processing**
3. **Retry/backoff and dead-letter queue**
4. **Webhook endpoint registration**
5. **Signed webhook delivery**
6. **Idempotency keys**
7. **Tenant isolation and API keys**
8. **Scheduler service**
9. **Structured logs and metrics**
10. **Docker Compose and GitHub Actions**
11. **README, demo script, screenshots, resume bullets**

