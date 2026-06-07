#!/usr/bin/env bash
# Capstone 6 Demo Flow
#
# Usage:
#   export RF_API_KEY=<raw key from scripts/seed.py>
#   export RF_BASE_URL=http://localhost:8000   # default
#   bash scripts/capstone6_demo_flow.sh
#
# Prerequisites (live sections marked [LIVE]):
#   - PostgreSQL and Redis running (docker compose up -d postgres redis)
#   - API server running   (docker compose up -d api  OR  uv run uvicorn app.main:app)
#   - At least one workspace + API key seeded (uv run python scripts/seed.py)
#
# Sections that show static/offline output are marked [OFFLINE] and do not
# require a live server. RF_API_KEY is still required for the variable
# assignment but is never sent to an external service in those sections.
#
# Secrets: RF_API_KEY is read from the environment. It is never committed to
# any file and is masked in printed commands.

set -euo pipefail

BASE="${RF_BASE_URL:-http://localhost:8000}"
KEY="${RF_API_KEY:?RF_API_KEY must be set -- export RF_API_KEY=<raw key>}"
BOLD="\033[1m"
RESET="\033[0m"
SEP="------------------------------------------------------------"

header() {
  echo -e "\n${BOLD}${SEP}${RESET}"
  echo -e "${BOLD}>>> $*${RESET}"
  echo -e "${BOLD}${SEP}${RESET}"
}

run() {
  printf '+ %s\n' "$*" | sed "s|${KEY}|***REDACTED***|g" >&2
  "$@"
  printf '\n' >&2
}

# ---------------------------------------------------------------------------
# 1. [LIVE] Health checks
# ---------------------------------------------------------------------------
header "1. [LIVE] Health checks"
run curl -sf "${BASE}/health/live"  | jq .
run curl -sf "${BASE}/health/ready" | jq .

# ---------------------------------------------------------------------------
# 2. [LIVE] X-Request-ID echo (Capstone 6 observability)
# ---------------------------------------------------------------------------
header "2. [LIVE] X-Request-ID echo"
cat <<'NOTE'
The request-id middleware (app/core/request_context.py) generates a
server-side X-Request-ID of the form req_<random hex> (secrets.token_hex)
on every request that does not already carry one.
Clients can supply their own X-Request-ID; the server will echo it back unchanged.
NOTE

echo "--- Server-generated X-Request-ID (no header sent) ---"
run curl -si "${BASE}/health/live" | grep -i "x-request-id"

echo ""
echo "--- Client-supplied X-Request-ID echoed back ---"
CLIENT_RID="test-rid-$(date +%s)"
run curl -si "${BASE}/health/live" \
  -H "X-Request-ID: ${CLIENT_RID}" | grep -i "x-request-id"

# ---------------------------------------------------------------------------
# 3. [LIVE] Metrics summary (Capstone 6 -- requires X-Api-Key)
# ---------------------------------------------------------------------------
header "3. [LIVE] GET /api/v1/metrics/summary  (workspace-scoped)"
cat <<'NOTE'
Returns aggregate job and webhook-delivery counts for the authenticated
workspace. No external metrics store required; counts are SQL aggregates
against the primary Postgres database.

Expected shape:
  {
    "workspace_id": "...",
    "jobs_by_status": {"pending": N, "running": N, "dead_letter": N},
    "webhook_deliveries_by_status": {"pending": N, "succeeded": N, "dead_letter": N},
    "schedules_by_status": {"active": N, "inactive": N},
    "dead_letter_jobs": N,
    "dead_letter_webhooks": N,
    "totals": {"jobs": N, "webhook_deliveries": N, "schedules": N}
  }
NOTE
run curl -sf "${BASE}/api/v1/metrics/summary" \
  -H "X-Api-Key: ${KEY}" | jq .

# ---------------------------------------------------------------------------
# 4. [LIVE] Create a job and observe it in metrics
# ---------------------------------------------------------------------------
header "4. [LIVE] Create a job, then re-check metrics"
JOB=$(curl -sf -X POST "${BASE}/api/v1/jobs" \
  -H "X-Api-Key: ${KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "job_type": "report.generate",
    "payload": {"report": "monthly", "format": "pdf"},
    "idempotency_key": "capstone6-demo-job-001"
  }')
echo "$JOB" | jq '{id, status, job_type}'
JOB_ID=$(echo "$JOB" | jq -r '.id')
echo "Job ID: ${JOB_ID}"

echo ""
echo "--- Metrics after job creation ---"
run curl -sf "${BASE}/api/v1/metrics/summary" \
  -H "X-Api-Key: ${KEY}" | jq '.jobs_by_status'

# ---------------------------------------------------------------------------
# 5. [OFFLINE] Structured JSON logging proof
# ---------------------------------------------------------------------------
header "5. [OFFLINE] Structured JSON logging (app/core/logging.py)"
cat <<'NOTE'
app/core/logging.py configures the root logger with a JSON formatter.
Log lines emitted by the worker, scheduler, and webhook delivery service
include structured fields such as:

  {"timestamp": "2026-06-07T12:00:00Z", "level": "INFO",
   "message": "job claimed", "job_id": "550e8400-...", "worker_id": "w-1"}

  {"timestamp": "2026-06-07T12:00:01Z", "level": "INFO",
   "message": "webhook delivered", "delivery_id": "a1b2c3-...",
   "status_code": 200, "latency_ms": 42}

To observe live logs:
  docker compose up api worker scheduler
  # Structured JSON lines stream to stdout.

Test coverage: tests/test_request_id.py (5 tests) confirms X-Request-ID
injection and echo; tests/test_metrics.py (5 tests) confirms metrics endpoint
output shape and workspace scoping.
NOTE

# ---------------------------------------------------------------------------
# 6. [OFFLINE] Docker Compose service map
# ---------------------------------------------------------------------------
header "6. [OFFLINE] Docker Compose -- all services"
cat <<'NOTE'
docker compose up        # starts all six services:
  api           -- FastAPI on :8000
  worker        -- background job processor
  scheduler     -- cron-schedule poll loop
  postgres      -- PostgreSQL 16 on :5432
  redis         -- Redis 7 on :6379
  mock-receiver -- HMAC-verifying test receiver on :9000

Verify Compose config (no live Docker required):
  docker compose config

Run migrations against live Postgres:
  docker compose up -d postgres
  uv run alembic upgrade head

Build the Docker image locally:
  docker build -t reliableflow:dev .
NOTE

# ---------------------------------------------------------------------------
# 7. [OFFLINE] CI pipeline proof
# ---------------------------------------------------------------------------
header "7. [OFFLINE] GitHub Actions CI (.github/workflows/ci.yml)"
cat <<'NOTE'
Three CI jobs defined:

  test
    - ruff check (lint)
    - ruff format --check (format-check)
    - alembic upgrade head against a Postgres service container
    - pytest with coverage; uploads coverage artifact

  migration-check
    - alembic heads     (confirms single head)
    - alembic upgrade head --sql  (offline DDL review)

  docker-build
    - docker build      (confirms image builds)

Run linting and tests locally (no DB required):
  make lint         # ruff check
  make format-check # ruff format --check
  make test         # 204 tests, all mocked/ASGITransport

Offline migration DDL review:
  uv run alembic upgrade head --sql
  # Prints DDL for all tables through migration 0004.
NOTE

# ---------------------------------------------------------------------------
# 8. [OFFLINE] Honest caveats
# ---------------------------------------------------------------------------
header "8. Known limitations (honest caveats)"
cat <<'NOTE'
- No live-DB concurrency proof. FOR UPDATE SKIP LOCKED behavior is verified
  via compiled SQL inspection only, not against a live PostgreSQL instance.
- All tests use mocked/faked DB sessions and in-process ASGITransport; no
  live-DB or live-HTTP integration proof exists.
- No async webhook dispatcher poller. Replayed deliveries return to pending
  but are not auto-dispatched.
- Dockerfile is single-stage with root user; multi-stage / non-root not implemented.
- actor_id=None for replay audit events; key UUID extraction deferred.
- Migration DDL verified offline only; no live-DB migration in CI.
NOTE

echo -e "\n${BOLD}Capstone 6 demo flow complete.${RESET}"
