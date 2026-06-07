#!/usr/bin/env bash
# Capstone 5 Proof Demo Flow
#
# Usage:
#   export RF_API_KEY=<raw key from scripts/seed.py>
#   export RF_BASE_URL=http://localhost:8000      # default
#   bash scripts/capstone5_demo_flow.sh
#
# Prerequisites:
#   - PostgreSQL and Redis running (docker compose up -d postgres redis)
#   - API server running (docker compose up -d api OR uv run uvicorn app.main:app)
#   - At least one workspace + API key seeded (uv run python scripts/seed.py)
#
# This script is a curl-based walkthrough. It does NOT require live secrets
# committed to any file; the key is read from the RF_API_KEY env var.
#
# run() calls print redacted commands to stderr; direct curl assignments do not print command text.

set -euo pipefail

BASE="${RF_BASE_URL:-http://localhost:8000}"
KEY="${RF_API_KEY:?RF_API_KEY must be set}"
BOLD="\033[1m"
RESET="\033[0m"
SEP="------------------------------------------------------------"

header() {
  echo -e "\n${BOLD}${SEP}${RESET}"
  echo -e "${BOLD}>>> $*${RESET}"
  echo -e "${BOLD}${SEP}${RESET}"
}

run() {
  # Print redacted command to stderr so piped consumers (e.g. jq) only receive
  # real command output; KEY is masked to avoid leaking it in logs.
  printf '+ %s\n' "$*" | sed "s|${KEY}|***REDACTED***|g" >&2
  "$@"
  printf '\n' >&2
}

# ---------------------------------------------------------------------------
# 1. Health check
# ---------------------------------------------------------------------------
header "1. Health check"
run curl -sf "${BASE}/health/live" | jq .
run curl -sf "${BASE}/health/ready" | jq .

# ---------------------------------------------------------------------------
# 2. Schedule CRUD
# ---------------------------------------------------------------------------
header "2a. Create a schedule (POST /api/v1/schedules)"
SCHED=$(curl -sf -X POST "${BASE}/api/v1/schedules" \
  -H "X-Api-Key: ${KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Nightly Report",
    "job_type": "report.generate",
    "cron_expression": "0 2 * * *",
    "payload_template_json": {"report": "daily", "format": "pdf"}
  }')
echo "$SCHED" | jq .
SCHED_ID=$(echo "$SCHED" | jq -r '.id')
echo "Schedule ID: ${SCHED_ID}"

header "2b. List schedules (GET /api/v1/schedules)"
run curl -sf "${BASE}/api/v1/schedules" \
  -H "X-Api-Key: ${KEY}" | jq '{total: .total, first_name: .items[0].name}'

header "2c. Get schedule detail (GET /api/v1/schedules/{schedule_id})"
run curl -sf "${BASE}/api/v1/schedules/${SCHED_ID}" \
  -H "X-Api-Key: ${KEY}" | jq '{id, name, cron_expression, is_active, next_run_at}'

header "2d. Patch schedule -- disable (PATCH /api/v1/schedules/{schedule_id})"
run curl -sf -X PATCH "${BASE}/api/v1/schedules/${SCHED_ID}" \
  -H "X-Api-Key: ${KEY}" \
  -H "Content-Type: application/json" \
  -d '{"is_active": false}' | jq '{id, is_active}'

header "2e. Re-enable and rename schedule"
run curl -sf -X PATCH "${BASE}/api/v1/schedules/${SCHED_ID}" \
  -H "X-Api-Key: ${KEY}" \
  -H "Content-Type: application/json" \
  -d '{"name": "Nightly Report (renamed)", "is_active": true}' | jq '{id, name, is_active}'

header "2f. Delete schedule (DELETE /api/v1/schedules/{schedule_id})"
HTTP_STATUS=$(curl -sf -o /dev/null -w "%{http_code}" -X DELETE \
  "${BASE}/api/v1/schedules/${SCHED_ID}" \
  -H "X-Api-Key: ${KEY}")
echo "DELETE response status: ${HTTP_STATUS}  (expected 204)"

# ---------------------------------------------------------------------------
# 3. Scheduler idempotency key format proof
# ---------------------------------------------------------------------------
header "3. Scheduler idempotency key format"
cat <<'NOTE'
The scheduler (app/scheduler/main.py::process_one_schedule) builds:
  idempotency_key = f"{schedule.id}:{scheduled_run_time.isoformat()}"

Example (values are illustrative):
  schedule_id     = 550e8400-e29b-41d4-a716-446655440000
  scheduled_run_time = 2026-06-08T02:00:00+00:00
  idempotency_key = 550e8400-e29b-41d4-a716-446655440000:2026-06-08T02:00:00+00:00

This key is stored on the Job row via the jobs.idempotency_key column, which
has a partial unique index on (workspace_id, idempotency_key). If the scheduler
restarts and polls the same slot again, the pre-check query (select Job where
idempotency_key = ...) short-circuits before INSERT, preventing duplicate jobs.

Test coverage: tests/test_scheduler_service.py::TestProcessOneSchedule::
  test_job_has_correct_idempotency_key
  test_duplicate_pre_check_skips_job_creation
  test_integrity_error_returns_false_without_exception
NOTE

# ---------------------------------------------------------------------------
# 4. Dead-letter job replay
# ---------------------------------------------------------------------------
header "4. Dead-letter job replay"
cat <<'NOTE'
Prerequisites for this section:
  - A job must be in dead_letter status. Manually set one via the worker
    exhausting its retry budget, or seed one directly in the database for demo.

Example curl (substitute real job UUID):
  JOB_ID=<dead-letter-job-uuid>

  # List dead-letter jobs
  curl -sf "${BASE}/api/v1/dead-letter/jobs" \
    -H "X-Api-Key: ${KEY}" | jq '{total, first: .items[0].id}'

  # Replay -- moves dead_letter -> pending
  curl -sf -X POST "${BASE}/api/v1/dead-letter/jobs/${JOB_ID}/replay" \
    -H "X-Api-Key: ${KEY}" | jq '{id, status}'
  # Expected: {"id": "...", "status": "pending"}

Audit event: audit_events row with event_type="dead_letter_job_replayed",
  actor_type="api_key", entity_type="job", entity_id=<job_id>

Test coverage (mocked): tests/test_dead_letter.py::
  test_replay_dead_letter_job_returns_pending
  test_replay_dead_letter_job_writes_audit_event
  test_replay_non_dead_letter_job_returns_409
NOTE

# ---------------------------------------------------------------------------
# 5. Dead-letter webhook replay
# ---------------------------------------------------------------------------
header "5. Dead-letter webhook replay"
cat <<'NOTE'
Prerequisites: a WebhookDelivery row with status=dead_letter.

Example curl (substitute real delivery UUID):
  DELIVERY_ID=<dead-letter-delivery-uuid>

  # List dead-letter webhook deliveries
  curl -sf "${BASE}/api/v1/dead-letter/webhooks" \
    -H "X-Api-Key: ${KEY}" | jq '{total, first: .items[0].id}'

  # Replay -- moves dead_letter -> pending, resets attempt_count=0
  curl -sf -X POST "${BASE}/api/v1/dead-letter/webhooks/${DELIVERY_ID}/replay" \
    -H "X-Api-Key: ${KEY}" | jq '{id, status, attempt_count, next_attempt_at}'
  # Expected: {"id": "...", "status": "pending", "attempt_count": 0, ...}

Audit event: audit_events row with event_type="dead_letter_webhook_replayed",
  actor_type="api_key", entity_type="webhook_delivery", entity_id=<delivery_id>

Test coverage (mocked): tests/test_dead_letter.py::
  test_replay_dead_letter_webhook_resets_to_pending
  test_replay_dead_letter_webhook_writes_audit_event
  test_replay_non_dead_letter_webhook_returns_409
NOTE

# ---------------------------------------------------------------------------
# 6. Audit events DDL proof
# ---------------------------------------------------------------------------
header "6. audit_events DDL (offline)"
cat <<'NOTE'
  uv run alembic upgrade head --sql

  Produces (excerpt from migration 0004):

    CREATE TABLE audit_events (
        id UUID DEFAULT gen_random_uuid() NOT NULL,
        workspace_id UUID NOT NULL,
        actor_type TEXT NOT NULL,
        actor_id UUID,
        event_type TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id UUID NOT NULL,
        metadata_json JSONB,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
        PRIMARY KEY (id),
        FOREIGN KEY(workspace_id) REFERENCES workspaces (id) ON DELETE CASCADE
    );

  Events written by Capstone 5:
    - scheduled_job_created   (actor_type=system, entity_type=schedule)
    - dead_letter_job_replayed (actor_type=api_key, entity_type=job)
    - dead_letter_webhook_replayed (actor_type=api_key, entity_type=webhook_delivery)
NOTE

echo -e "\n${BOLD}Demo flow complete.${RESET}"
