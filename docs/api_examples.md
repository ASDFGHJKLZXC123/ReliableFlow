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

# 3. run tests (no live services required — all mocked)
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
