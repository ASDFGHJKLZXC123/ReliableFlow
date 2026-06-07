# Capstone 2 Start — Pre-Build Scope Log

**Date:** 2026-06-06  
**Status:** PRE-BUILD  
**Target deliverable:** v0.3-worker-retry

---

## Starting Point

- **Locked commit:** `5f113dd` — v0.2-job-api
- **Capstone 1 result:** 45 passing tests, `make lint` clean, `uv lock --check` clean, `alembic heads` at `0001`.
- **Worker state:** `app/workers/main.py` is a single-line placeholder with no logic.
- **`job_attempts` table:** exists in the migration and model but is never written to by any current code.
- **Known deferred issue:** idempotency race condition (application-layer check is non-atomic; hardening deferred to Capstone 4).

---

## Capstone 2 Goal

Implement a functional background worker that safely claims and processes jobs, records attempt history, retries failures with backoff, promotes exhausted jobs to `dead_letter`, and recovers stuck `running` jobs. Deliver `v0.3-worker-retry`.

---

## In Scope

| Area | Detail |
|---|---|
| Worker entrypoint | `app/workers/main.py` — poll loop, graceful shutdown on SIGTERM/SIGINT |
| Job claiming | `SELECT … FOR UPDATE SKIP LOCKED LIMIT 1` inside a transaction; update `status → running`, increment `attempt_count`, set `locked_by` and `locked_until` |
| Job handlers | Dispatch by `job_type`; at minimum `email.mock_send` and `report.generate` for test coverage; all handlers return success or raise an exception |
| `job_attempts` population | Write one row per attempt: `attempt_number`, `status`, `started_at`, `finished_at`, `error_message` |
| Retry / backoff | On failure: if `attempt_count < max_attempts` set `status → pending` and advance `run_after` using deterministic-injectable backoff; if `attempt_count >= max_attempts` set `status → dead_letter` |
| Dead-letter promotion | `failed → dead_letter` via `is_valid_transition`; use the existing transition service |
| Stuck-job recovery | Separate recovery pass: find `status = running AND locked_until < now()`; reset to `pending`, clear `locked_by`/`locked_until` |
| Worker logs | Structured log lines per job: `worker_id`, `job_id`, `attempt_number`, `status`, `duration_ms` |
| Deterministic test helpers | Injectable `now()` and backoff-delay functions so retry timing is predictable in tests |
| Tests (7 required) | `test_worker_claims_pending_job`, `test_worker_marks_job_succeeded`, `test_worker_records_attempt`, `test_worker_retries_failed_job`, `test_worker_moves_job_to_dead_letter`, `test_invalid_status_transition_fails`, `test_stuck_running_job_is_recovered` |

---

## Required Model / Migration Considerations

The current `Job` model is missing several fields required by the worker. A second Alembic migration (`0002_capstone2_worker_fields.py`) is needed unless all fields can be sourced from elsewhere (they cannot).

**Fields to add to `jobs`:**

| Field | Type | Purpose |
|---|---|---|
| `run_after` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | Worker skips jobs where `run_after > now()` (enables backoff scheduling) |
| `attempt_count` | `INT NOT NULL DEFAULT 0` | Tracks how many times the job has been attempted |
| `max_attempts` | `INT NOT NULL DEFAULT 5` | Threshold before `dead_letter` promotion |
| `locked_by` | `TEXT NULL` | Worker ID that holds the current claim |
| `locked_until` | `TIMESTAMPTZ NULL` | Expiry for stuck-job detection |
| `last_error` | `TEXT NULL` | Last failure message; convenience field for debugging |

**Indexes to add:**

```sql
CREATE INDEX idx_jobs_ready
ON jobs (status, run_after, priority, created_at);
```

(The existing `ix_jobs_workspace_status` index is preserved; no index changes to `job_attempts`.)

**Migration rules:**
- Add columns with safe defaults so existing rows are valid immediately.
- Do not modify the `jobstatus` PostgreSQL enum (all statuses already exist).
- Existing API behavior (`POST /api/v1/jobs`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{job_id}`) must continue to pass all 45 existing tests after migration model changes land.
- `run_after` should be accepted as an optional field in `POST /api/v1/jobs` (default to `now()`); update the job creation schema if needed without breaking existing API tests.

---

## State-Machine Rule

All status writes must go through `app/services/transitions.py` (`is_valid_transition`). The worker must not write arbitrary status values directly to the ORM model without first validating the transition. If a transition is invalid, the worker should log and skip rather than corrupt state.

The transition map at Capstone 1 close:

```
pending → running, canceled
running → succeeded, failed, canceled
failed  → dead_letter, pending
```

`dead_letter → pending` is listed in `BUILDING_PLAN.md` for replay (Capstone 5 scope). Do not add it to `VALID_TRANSITIONS` in Capstone 2 unless the stuck-job recovery path specifically requires it.

---

## Out of Scope

- Webhook delivery and webhook endpoint CRUD (Capstone 3)
- Scheduler / cron service (Capstone 5)
- Admin dashboard (Capstone 7)
- CI/CD pipeline (Capstone 6)
- Production queue infrastructure (Redis-backed job signaling, Celery, etc.)
- Idempotency race hardening (Capstone 4)
- Tenant isolation tests (Capstone 4)
- Audit events (Capstone 5–6)

---

## Verification Expectations

All of these must pass before Capstone 2 is considered complete:

| Check | Command |
|---|---|
| Lint | `make lint` |
| Tests (all, including new) | `make test` |
| Lock file consistent | `uv lock --check` |
| Single Alembic head | `uv run alembic heads` |
| Offline migration SQL | `uv run alembic upgrade head --sql` (must include new columns and index) |
| Transition import | `python -c "from app.services.transitions import VALID_TRANSITIONS"` |

All 45 existing tests must continue to pass. The 7 new worker tests must pass. Total target: 52+ passing tests.

---

## Known Risks

| Risk | Detail |
|---|---|
| No live DB in current test suite | All tests use mocked sessions. Row-lock behavior (`FOR UPDATE SKIP LOCKED`) cannot be verified without a live PostgreSQL instance. Concurrency correctness is deferred to Capstone 6's `test_two_workers_do_not_process_same_job`. |
| Stuck-job recovery timing | Recovery relies on `locked_until < now()`. Without a live DB or injectable clock, tests must mock `now()` or use in-memory session patterns. |
| Model change breaks existing tests | Adding new non-nullable columns without defaults (e.g., `run_after`) could break existing factory/mock patterns in `tests/test_jobs.py`. Use server-side defaults in the migration and Python-side defaults in the ORM model. |
| Idempotency race from Capstone 1 | Remains deferred. Worker does not interact with the `idempotency_key` path; no regression risk in Capstone 2. |
| `job_status.py` compatibility wrapper | Still has no callers and can be removed, but doing so is outside Capstone 2 scope. Do not touch unless it causes a lint or import error. |
