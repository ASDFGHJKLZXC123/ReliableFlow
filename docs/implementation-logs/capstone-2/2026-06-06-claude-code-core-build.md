# Implementation Log — Capstone 2 Core Build

**Date:** 2026-06-06
**Role:** Claude Code Core Build
**Status:** Fix iteration 3 complete — ready for independent verification — NOT locked
**Target deliverable:** v0.3-worker-retry

---

## What Was Implemented

### Model changes — `app/models/job.py`

Added seven new columns to the `Job` ORM model:

| Column | Type | Default |
|---|---|---|
| `priority` | `Integer` | `0` |
| `run_after` | `DateTime(timezone=True)` | `lambda: datetime.now(timezone.utc)` / `func.now()` |
| `attempt_count` | `Integer` | `0` |
| `max_attempts` | `Integer` | `5` |
| `locked_by` | `Text` | `NULL` |
| `locked_until` | `DateTime(timezone=True)` | `NULL` |
| `last_error` | `Text` | `NULL` |

Added `idx_jobs_ready` composite index (`status`, `run_after`, `priority`, `created_at`) to `__table_args__`.

Added `worker_id` to the `JobAttempt` ORM model; migration 0002 adds the corresponding `job_attempts.worker_id` column.

### Migration — `alembic/versions/0002_capstone2_worker_retry.py`

New Alembic migration chained from `0001`. Adds the seven `jobs` columns above, the `worker_id` column on `job_attempts`, and two indexes:

- `idx_jobs_ready` — worker claim query index
- `ix_jobs_locked_until` — recovery pass index (`status`, `locked_until`)

The non-null `jobs` columns (`priority`, `run_after`, `attempt_count`, and `max_attempts`) use server-side defaults so existing rows remain valid immediately after upgrade; nullable lock/error fields (`locked_by`, `locked_until`, `last_error`) and `job_attempts.worker_id` need no defaults for existing rows. The `jobstatus` PostgreSQL enum is not touched.

`downgrade()` reverses all additions in reverse order.

### Retry helper — `app/services/retry.py` (new file)

Pure functions with no I/O:

- `RETRY_DELAYS_SECONDS = (30, 120, 300, 900)` — four-step backoff ladder.
- `calculate_retry_delay_seconds(attempt_number, jitter_seconds=0)` — clamps to last table entry for high attempt numbers; raises `ValueError` for `attempt_number < 1` or `jitter_seconds < 0`.
- `calculate_next_run_after(attempt_number, now, jitter_seconds=0)` — returns `now + timedelta(seconds=delay)`.
- `should_dead_letter(attempt_count, max_attempts=5)` — returns `True` when `attempt_count >= max_attempts`.

### Transition service — `app/services/transitions.py` (modified)

Added two transitions required by the worker:

- `running → pending` (recovery path for stuck-job reset without a new attempt)
- `failed → pending` (retry rescheduling path)

`apply_transition(job, new_status)` function added: validates via `is_valid_transition`, raises `InvalidTransitionError` on failure, then sets `job.status`.

### Compatibility wrapper — `app/services/job_status.py` (modified)

Re-exported `apply_transition` and `InvalidTransitionError` from `transitions.py` so existing callers are not broken. No new logic added.

### Worker service — `app/services/worker.py` (new file)

Three async functions:

**`claim_next_job(db, config, now)`**
- Executes `SELECT … FOR UPDATE SKIP LOCKED LIMIT 1` filtered by `status=pending` and `run_after <= now`, ordered by `priority DESC, created_at ASC`.
- On claim: calls `apply_transition(job, running)`, increments `attempt_count`, sets `locked_by` and `locked_until`, flushes.

**`process_job_once(db, config, handlers=None, now_fn=None)`**
- Calls `claim_next_job`; returns `None` if queue empty.
- Creates a `JobAttempt` row (`status=running`) and flushes.
- Dispatches to the handler for `job.job_type`; missing handler raises `ValueError` and is treated as failure.
- **Success path:** `apply_transition(job, succeeded)`, `attempt.status = succeeded`.
- **Failure path:** `apply_transition(job, failed)`, sets `job.last_error`. Then branches:
  - If `should_dead_letter`: `apply_transition(job, dead_letter)`, `attempt.status = dead_letter`.
  - Else: `apply_transition(job, pending)`, advances `job.run_after`, `attempt.status = failed`.
- Clears `locked_by`/`locked_until`, commits.

**`recover_stuck_jobs(db, now, limit=100)`**
- Selects `status=running AND locked_until < now` with `FOR UPDATE SKIP LOCKED`.
- Resets each job to `pending`, clears lock fields, flushes, commits.
- Returns count of recovered jobs.

`WorkerConfig` dataclass holds `worker_id`, `lock_seconds=300`, `jitter_seconds=0`.

Default handlers registered: `email.mock_send` and `report.generate` (both no-ops).

### Worker entrypoint — `app/workers/main.py` (modified)

Replaced single-line placeholder with a full async poll loop:

- Generates a UUID `worker_id` on startup.
- Loops: acquires an `AsyncSessionLocal` session per iteration, calls `process_job_once`, sleeps `POLL_INTERVAL_SECONDS=5` only when the queue is empty.
- Runnable via `python -m app.workers.main`.

Graceful SIGTERM/SIGINT handling added in fix iteration 2 (see below).

### Tests — `tests/test_retry.py` (new file)

14 unit tests covering `calculate_retry_delay_seconds`, `calculate_next_run_after`, and `should_dead_letter`. All use deterministic inputs; no DB or I/O.

### Tests — `tests/test_worker.py` (new file)

20 unit tests across seven classes using `AsyncMock`/`MagicMock` fake DB sessions (no live DB):

| Class | Tests |
|---|---|
| `TestApplyTransition` | 5 — valid/invalid transitions, terminal states |
| `TestClaimNextJob` | 3 — none returned, claim sets fields, lock_seconds respected |
| `TestProcessJobOnceSuccess` | 2 — status/lock cleared, attempt record created |
| `TestProcessJobOnceFailure` | 3 — retry reschedule, dead-letter promotion, missing handler |
| `TestRecoverStuckJobs` | 2 — resets stuck jobs, zero count on empty |
| `TestStructuredLogFields` | 3 — `job_claimed`, `job_succeeded`, `job_recovered` structured log fields |
| `TestShutdownFlag` | 2 — shutdown flag read and signal-handler mutation |

---

## Files Changed

| File | Change type |
|---|---|
| `app/models/job.py` | Modified — added 7 columns, `idx_jobs_ready` index |
| `alembic/versions/0002_capstone2_worker_retry.py` | New |
| `app/services/retry.py` | New |
| `app/services/transitions.py` | Modified — added `running→pending`, `failed→pending`, `apply_transition` |
| `app/services/job_status.py` | Modified — re-exported new symbols |
| `app/services/worker.py` | New |
| `app/workers/main.py` | Modified — replaced placeholder with poll loop |
| `tests/test_retry.py` | New |
| `tests/test_worker.py` | New |

---

## Commands Run

None run by Claude Code in this pass. All verification is delegated to the independent verification sub-agent.

**Expected verification commands:**

```bash
make lint
make test
uv lock --check
uv run alembic heads            # must show single head: 0002
uv run alembic upgrade head --sql   # offline SQL must include new columns and indexes
python -c "from app.services.transitions import VALID_TRANSITIONS"
```

**Confirmed test counts (fix iteration 3):** 80 tests pass. `tests/test_retry.py`: 14 tests; `tests/test_worker.py`: 20 tests; `tests/test_jobs.py`: 18 tests (including `test_create_job_with_run_after_passes_to_job`).

---

## Known Concerns

1. **No live DB row-lock proof.** `FOR UPDATE SKIP LOCKED` is present in the ORM query but cannot be exercised by the fake-session tests. Concurrent-worker correctness is deferred to Capstone 6.

2. **Fake DB tests only.** `AsyncMock` replaces the SQLAlchemy session throughout. ORM relationship loading, flush ordering, and real transaction rollback behavior are not validated in this pass.

3. **Recovery does not charge an attempt.** `recover_stuck_jobs` transitions `running → pending` without incrementing `attempt_count` or writing a `JobAttempt` row. This matches the scope spec (recovery is a liveness reset, not a new attempt), but means a stuck job can be recovered indefinitely without consuming its retry budget.

4. **Attempt status is `failed` while job returns to `pending` on retry.** This is intentional: the attempt row records the outcome of the individual execution (`failed`), while the job record's status reflects the next queued state (`pending`). Verifier should confirm this is acceptable to the product spec.

5. **`process_job_once` uses simple default handlers only.** `email.mock_send` and `report.generate` are no-ops. Real handler dispatch is out of scope for Capstone 2.

6. **`job_status.py` compatibility wrapper has no production callers.** Noted in the Capstone 2 start log as a known deferred issue; not removed in this pass.

---

---

## Fix Iteration 2 (2026-06-06)

### Changes made

**`app/workers/main.py`**
- Added `_shutdown` module-level flag, `request_shutdown(signum, frame)` signal handler, and `is_shutdown_requested()` helper.
- `run_worker()` installs `signal.SIGTERM` and `signal.SIGINT` handlers at startup, checks `_shutdown` on each loop iteration, and logs `worker_stopped` on clean exit.
- `print(f"Worker started")` replaced with `logger.info("worker_started", ...)`.

**`app/services/worker.py`**
- `job_claimed` log: added `status="running"` and `duration_ms=0` fields.
- `job_recovered` log: added `worker_id="recovery"`, `attempt_number=job.attempt_count`, and `duration_ms=0` fields.

**`tests/test_worker.py`**
- Added import for `is_shutdown_requested`, `request_shutdown` from `app.workers.main`.
- Added `TestStructuredLogFields` class with three tests: `job_claimed` fields, `job_succeeded` fields, `job_recovered` fields (all use `caplog`).
- Added `TestShutdownFlag` class with two tests: `is_shutdown_requested` returns bool, `request_shutdown` sets the flag.

**`tests/test_jobs.py`**
- Added `test_create_job_with_run_after_passes_to_job`: verifies that a `run_after` datetime in the POST body is forwarded to the `Job` constructor.

### Known gaps resolved

- Gap 1 (graceful shutdown) — resolved.
- Gap 2 (structured log fields) — resolved.
- Gap 3 (focused tests) — resolved.

### Remaining concerns

- Gap 6 from iteration 1 (no SIGTERM/SIGINT handling) is now resolved; removed from known concerns above.
- All other concerns from the original log remain unchanged.

---

## Fix Iteration 3 (2026-06-06)

### Changes made

**`tests/test_jobs.py`**
- Removed unused `job = _job(ws.id)` variable in `test_create_job_with_run_after_passes_to_job`.
- Removed redundant local `from datetime import timezone` import (already imported at module top).
- Replaced no-op `mock_db.refresh` lambda with `_populate_job` helper that sets `id`, `status`, `created_at`, and `updated_at` on the job object so `JobRead.model_validate` succeeds.

### Verification

```
make lint  → PASS (All checks passed!)
make test  → 80 passed in 0.53s
uv lock --check  → PASS
uv run alembic heads  → single head: 0002
uv run alembic upgrade head --sql  → PASS (offline SQL)
python -c "from app.services.transitions import VALID_TRANSITIONS"  → PASS (imports)
```

---

## Final Status

**Fix iteration 3 complete. Ready for independent verification. Not locked.**

Verification sub-agent must run `make lint`, `make test`, `uv lock --check`, `alembic heads`, and offline SQL before this milestone can be accepted.
