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
